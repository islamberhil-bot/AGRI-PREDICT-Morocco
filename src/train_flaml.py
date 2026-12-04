from pathlib import Path
import pandas as pd
import numpy as np
import json
import joblib
import mlflow
import time

from flaml import AutoML
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error
)

Path("models/automl").mkdir(parents=True, exist_ok=True)
Path("reports/results").mkdir(parents=True, exist_ok=True)

train = pd.read_csv("data/processed/ml/train.csv")
val = pd.read_csv("data/processed/ml/validation.csv")

with open("models/feature_schema.json") as f:
    schema = json.load(f)

FEATURES = schema["features"]
CAT = schema["categorical"]
NUM = schema["numeric"]
TARGET = schema["target"]

preprocessor = ColumnTransformer([
    (
        "categories",
        OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False
        ),
        CAT
    ),
    ("numeric", "passthrough", NUM)
])

X_train = preprocessor.fit_transform(train[FEATURES])
X_val = preprocessor.transform(val[FEATURES])

y_train = train[TARGET]
y_val = val[TARGET]

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("AGRI-PREDICT-AutoML")

automl = AutoML()

settings = {
    "task": "regression",
    "metric": "rmse",
    "time_budget": 180,
    "estimator_list": ["rf", "xgboost", "catboost"],
    "eval_method": "holdout",
    "retrain_full": False,
    "seed": 42,
    "n_jobs": 4,
    "log_file_name": "reports/flaml_search.log",
    "verbose": 2
}

with mlflow.start_run(run_name="FLAML_AutoML"):

    start = time.perf_counter()

    automl.fit(
        X_train=X_train,
        y_train=y_train,
        X_val=X_val,
        y_val=y_val,
        **settings
    )

    duration = time.perf_counter() - start

    pred = np.maximum(automl.predict(X_val), 0)

    result = {
        "model": "FLAML",
        "estimator": automl.best_estimator,
        "val_r2": float(r2_score(y_val, pred)),
        "val_mae": float(mean_absolute_error(y_val, pred)),
        "val_rmse": float(np.sqrt(
            mean_squared_error(y_val, pred)
        )),
        "train_seconds": duration
    }

    mlflow.log_param("algorithm", automl.best_estimator)

    mlflow.log_params({
        k: str(v)
        for k, v in automl.best_config.items()
    })

    mlflow.log_metrics({
        k: v for k, v in result.items()
        if isinstance(v, (int, float))
    })

    path = "models/automl/flaml_best.joblib"

    joblib.dump({
        "model": automl,
        "preprocessor": preprocessor,
        "features": FEATURES
    }, path)

    mlflow.log_artifact(path)

    pd.DataFrame([result]).to_csv(
        "reports/results/flaml_results.csv",
        index=False
    )

print("\nFLAML BEST ESTIMATOR:", automl.best_estimator)
print("BEST CONFIGURATION:", automl.best_config)

print("\nFLAML RESULTS:")
print(pd.DataFrame([result]).round(4).to_string(index=False))

print("\nFLAML COMPLETED")
