from pathlib import Path
import pandas as pd
import numpy as np
import joblib
import json
import hashlib
import mlflow

from datetime import datetime
from prefect import flow, task, get_run_logger
from mlflow.tracking import MlflowClient

ROOT = Path(__file__).resolve().parents[1]

@task(name="01 - Verify data sources", retries=1)
def verify_sources():

    logger = get_run_logger()

    sources = [
        ROOT / "data/raw/hcp",
        ROOT / "data/raw/faostat",
        ROOT / "data/raw/climate"
    ]

    for source in sources:

        assert source.exists(), f"Missing: {source}"

        files = [
            f for f in source.rglob("*")
            if f.is_file()
        ]

        assert files, f"Empty source: {source}"

        logger.info(
            f"{source.name}: {len(files)} files"
        )

    return True


@task(name="02 - Validate agricultural dataset")
def validate_dataset(sources_ok):

    logger = get_run_logger()

    path = ROOT / "data/processed/agri_predict_dataset.csv"

    df = pd.read_csv(path)

    assert len(df) == 3651
    assert not df.duplicated(
        ["year", "region", "location_key", "crop"]
    ).any()

    assert df.yield_t_ha.notna().all()
    assert np.isfinite(df.yield_t_ha).all()
    assert (df.yield_t_ha >= 0).all()

    result = {
        "records": len(df),
        "columns": len(df.columns),
        "crops": df.crop.nunique(),
        "provinces": df.location_key.nunique(),
        "regions": df.region.nunique(),
        "first_year": int(df.year.min()),
        "last_year": int(df.year.max()),
        "sha256": hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    }

    logger.info(result)

    return result


@task(name="03 - Validate chronological ML splits")
def verify_splits(dataset_info):

    logger = get_run_logger()

    train = pd.read_csv(
        ROOT / "data/processed/ml/train.csv"
    )

    val = pd.read_csv(
        ROOT / "data/processed/ml/validation.csv"
    )

    test = pd.read_csv(
        ROOT / "data/processed/ml/test.csv"
    )

    assert len(train) == 2134
    assert len(val) == 785
    assert len(test) == 732

    assert train.year.max() < val.year.min()
    assert val.year.max() < test.year.min()

    result = {
        "train": len(train),
        "validation": len(val),
        "test": len(test)
    }

    logger.info(result)

    return result


@task(name="04 - Verify trained model")
def verify_model(splits):

    logger = get_run_logger()

    path = ROOT / "models/production/agri_predict_v1.joblib"

    model = joblib.load(path)

    with open(ROOT / "models/feature_schema.json") as f:
        schema = json.load(f)

    train = pd.read_csv(
        ROOT / "data/processed/ml/train.csv"
    )

    sample = train[schema["features"]].head(10)

    predictions = model.predict(sample)

    assert len(predictions) == 10
    assert np.isfinite(predictions).all()

    logger.info("Model prediction smoke test: OK")

    result = {
        "model": "RandomForest",
        "optimization": "FLAML",
        "features": len(schema["features"]),
        "file": str(path),
        "sha256": hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    }

    return result


@task(name="05 - Verify evaluation metrics")
def verify_metrics(model_info):

    logger = get_run_logger()

    with open(
        ROOT / "reports/evaluation/final_metrics.json"
    ) as f:

        metrics = json.load(f)

    assert np.isfinite(
        list(metrics.values())
    ).all()

    assert metrics["mae"] >= 0
    assert metrics["rmse"] >= 0

    logger.info(f"R2: {metrics['r2']}")
    logger.info(f"MAE: {metrics['mae']}")
    logger.info(f"RMSE: {metrics['rmse']}")

    logger.warning(
        "Prototype: limited within-crop performance"
    )

    return metrics


@task(name="06 - Verify MLflow Model Registry")
def verify_registry(metrics):

    logger = get_run_logger()

    mlflow.set_tracking_uri(
        "sqlite:///" + (ROOT / "mlflow.db").as_posix()
    )

    client = MlflowClient()

    model = client.get_model_version_by_alias(
        "AGRI-PREDICT-Morocco",
        "champion"
    )

    result = {
        "name": model.name,
        "version": model.version,
        "alias": "champion"
    }

    logger.info(result)

    return result


@task(name="07 - Verify XAI artifacts")
def verify_xai(registry):

    logger = get_run_logger()

    files = [
        "01_shap_importance.png",
        "02_shap_beeswarm.png",
        "03_shap_waterfall.png",
        "04_lime_explanation.html",
        "05_lime_explanation.png"
    ]

    for filename in files:

        path = ROOT / "reports/xai" / filename

        assert path.exists(), f"Missing: {filename}"
        assert path.stat().st_size > 0

        logger.info(f"Verified: {filename}")

    return {"artifacts": len(files)}


@task(name="08 - Generate pipeline report")
def generate_report(
    dataset, splits, model, metrics, registry, xai
):

    logger = get_run_logger()

    report = {
        "project": "AGRI-PREDICT Morocco",
        "date": datetime.now().isoformat(),
        "status": "SUCCESS",
        "dataset": dataset,
        "splits": splits,
        "model": model,
        "metrics": metrics,
        "registry": registry,
        "xai": xai,
        "deployment_scope": "Academic prototype",
        "limitations": [
            "Limited within-crop predictive performance",
            "Full-season climate inputs required"
        ]
    }

    output = ROOT / "reports/prefect"
    output.mkdir(parents=True, exist_ok=True)

    with open(
        output / "pipeline_report.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(report, f, indent=4, default=str)

    logger.info("PIPELINE COMPLETED SUCCESSFULLY")

    return report


@flow(name="AGRI-PREDICT-MLOps-Pipeline", log_prints=True)
def agri_predict_pipeline():

    sources = verify_sources.submit()

    dataset = validate_dataset.submit(sources)

    splits = verify_splits.submit(dataset)

    model = verify_model.submit(splits)

    metrics = verify_metrics.submit(model)

    registry = verify_registry.submit(metrics)

    xai = verify_xai.submit(registry)

    report = generate_report.submit(
        dataset, splits, model,
        metrics, registry, xai
    )

    return report.result()


if __name__ == "__main__":
    agri_predict_pipeline()

