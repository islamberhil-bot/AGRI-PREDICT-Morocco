from pathlib import Path
import joblib
import pandas as pd
import numpy as np
import json
import mlflow
import mlflow.sklearn

from sklearn.pipeline import Pipeline
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient

bundle = joblib.load(
    "models/automl/flaml_best.joblib"
)

features = bundle["features"]

pipeline = Pipeline([
    ("preprocessor", bundle["preprocessor"]),
    ("regressor", bundle["model"].model.estimator)
])

train = pd.read_csv("data/processed/ml/train.csv")
sample = train[features].head(10)

original = bundle["model"].predict(
    bundle["preprocessor"].transform(sample)
)

predictions = pipeline.predict(sample)

np.testing.assert_allclose(
    original, predictions,
    rtol=1e-6,
    atol=1e-6
)

print("MODEL EQUIVALENCE: OK")

Path("models/production").mkdir(
    parents=True, exist_ok=True
)

joblib.dump(
    pipeline,
    "models/production/agri_predict_v1.joblib"
)

signature = infer_signature(
    sample, predictions
)

with open("reports/evaluation/final_metrics.json") as f:
    metrics = json.load(f)

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("AGRI-PREDICT-Registry")

MODEL_NAME = "AGRI-PREDICT-Morocco"

with mlflow.start_run(run_name="Final_RandomForest"):

    mlflow.log_params({
        "algorithm": "RandomForest",
        "optimization": "FLAML",
        "training_records": len(train),
        "features": len(features)
    })

    mlflow.log_metrics({
        f"test_{k}": v
        for k, v in metrics.items()
    })

    info = mlflow.sklearn.log_model(
        sk_model=pipeline,
        name="model",
        signature=signature,
        input_example=sample,
        serialization_format="cloudpickle"
    )

    registered = mlflow.register_model(
        info.model_uri,
        MODEL_NAME
    )

client = MlflowClient()

client.set_registered_model_alias(
    MODEL_NAME,
    "champion",
    registered.version
)

client.update_model_version(
    name=MODEL_NAME,
    version=registered.version,
    description=(
        "Academic agricultural yield prototype. "
        "Strong global performance but limited "
        "within-crop prediction. "
        "Requires full-season climate inputs."
    )
)

print("\nMODEL REGISTERED SUCCESSFULLY")
print("NAME:", MODEL_NAME)
print("VERSION:", registered.version)
print("ALIAS: champion")
print("LOCAL MODEL: models/production/agri_predict_v1.joblib")
