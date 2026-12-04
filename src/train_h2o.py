from pathlib import Path
import pandas as pd
import numpy as np
import json
import time
import h2o
import mlflow

from h2o.automl import H2OAutoML
from h2o.estimators.xgboost import H2OXGBoostEstimator

from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error
)

Path("models/automl/h2o").mkdir(
    parents=True, exist_ok=True
)

with open("models/feature_schema.json") as f:
    schema = json.load(f)

FEATURES = schema["features"]
CAT = schema["categorical"]
TARGET = schema["target"]

h2o.init(
    max_mem_size="2G",
    nthreads=4,
    port=54321
)

train = h2o.import_file(
    "data/processed/ml/train.csv"
)

val = h2o.import_file(
    "data/processed/ml/validation.csv"
)

for col in CAT:
    train[col] = train[col].asfactor()
    val[col] = val[col].asfactor()

algorithms = ["DRF"]

if H2OXGBoostEstimator.available():
    algorithms.append("XGBoost")

print("AVAILABLE ALGORITHMS:", algorithms)

aml = H2OAutoML(
    max_runtime_secs=180,
    include_algos=algorithms,
    nfolds=0,
    sort_metric="RMSE",
    stopping_metric="RMSE",
    seed=42,
    project_name="AGRI_PREDICT_H2O"
)

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("AGRI-PREDICT-AutoML")

with mlflow.start_run(run_name="H2O_AutoML"):

    start = time.perf_counter()

    aml.train(
        x=FEATURES,
        y=TARGET,
        training_frame=train,
        validation_frame=val,
        leaderboard_frame=val
    )

    duration = time.perf_counter() - start

    print("\nH2O LEADERBOARD:")
    print(aml.leaderboard)

    leaderboard = aml.leaderboard.as_data_frame()

    leaderboard.to_csv(
        "reports/results/h2o_leaderboard.csv",
        index=False
    )

    y = val[TARGET].as_data_frame().to_numpy().ravel()

    pred = aml.leader.predict(val)
    pred = pred.as_data_frame().to_numpy().ravel()
    pred = np.maximum(pred, 0)

    result = {
        "model": "H2O",
        "estimator": aml.leader.algo,
        "val_r2": float(r2_score(y, pred)),
        "val_mae": float(mean_absolute_error(y, pred)),
        "val_rmse": float(np.sqrt(
            mean_squared_error(y, pred)
        )),
        "train_seconds": duration
    }

    mlflow.log_param("algorithm", aml.leader.algo)
    mlflow.log_param("model_id", aml.leader.model_id)

    mlflow.log_metrics({
        k: v for k, v in result.items()
        if isinstance(v, (float, int))
    })

    path = h2o.save_model(
        aml.leader,
        path=str(Path("models/automl/h2o").resolve()),
        force=True
    )

    mojo = aml.leader.download_mojo(
        path=str(Path("models/automl/h2o").resolve()),
        get_genmodel_jar=True
    )

    mlflow.log_artifact(path)
    mlflow.log_artifact(mojo)

    pd.DataFrame([result]).to_csv(
        "reports/results/h2o_results.csv",
        index=False
    )

print("\nH2O RESULTS:")
print(pd.DataFrame([result]).round(4).to_string(index=False))

print("\nBEST MODEL:", aml.leader.model_id)
print("SAVED MODEL:", path)
print("H2O FLOW: http://localhost:54321")
print("\nH2O COMPLETED")
