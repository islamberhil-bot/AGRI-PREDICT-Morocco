from pathlib import Path
import json
import os
import joblib
import pandas as pd
import numpy as np

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]

app = FastAPI(
    title="AGRI-PREDICT Morocco API",
    description="Agricultural yield estimation prototype",
    version="1.0.0"
)

model = joblib.load(
    ROOT / "models/production/agri_predict_v1.joblib"
)

with open(ROOT / "models/feature_schema.json") as f:
    schema = json.load(f)

FEATURES = schema["features"]

data = pd.read_csv(
    os.environ.get(
        "AGRI_DATASET_PATH",
        str(ROOT / "data/processed/agri_predict_dataset.csv")
    )
)

with open(
    ROOT / "reports/evaluation/final_metrics.json"
) as f:
    metrics = json.load(f)


class PredictionRequest(BaseModel):

    region: str
    province: str
    crop: str
    climate_reference_year: int = Field(ge=2014, le=2024)
    area_ha: float = Field(gt=0, allow_inf_nan=False)


@app.get("/")
def home():

    return {
        "project": "AGRI-PREDICT Morocco",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "model_loaded": True,
        "dataset_records": len(data)
    }


@app.get("/regions")
def regions():

    return sorted(data.region.unique().tolist())


@app.get("/provinces")
def provinces(region: str):

    selected = data[data.region == region]

    return sorted(
        selected.location_key.unique().tolist()
    )


@app.get("/crops")
def crops(region: str, province: str):

    selected = data[
        (data.region == region) &
        (data.location_key == province)
    ]

    return sorted(selected.crop.unique().tolist())


@app.get("/years")
def years(region: str, province: str, crop: str):

    selected = data[
        (data.region == region) &
        (data.location_key == province) &
        (data.crop == crop)
    ]

    return sorted(
        int(y) for y in selected.year.unique()
    )


@app.get("/model-info")
def model_info():

    return {
        "model": "Random Forest",
        "optimization": "FLAML",
        "version": 1,
        "registry_alias": "champion",
        "test_metrics": metrics,
        "features": len(FEATURES),
        "scope": "Academic prototype",
        "limitations": [
            "Limited within-crop performance",
            "Full-season climate inputs required",
            "Not a farm-level validated forecast"
        ]
    }


@app.post("/predict")
def predict(request: PredictionRequest):

    selected = data[
        (data.region == request.region) &
        (data.location_key == request.province) &
        (data.crop == request.crop) &
        (data.year == request.climate_reference_year)
    ]

    if selected.empty:
        raise HTTPException(
            status_code=404,
            detail="No historical climate scenario available"
        )

    X = selected[FEATURES].head(1)

    prediction = float(model.predict(X)[0])

    if not np.isfinite(prediction):
        raise HTTPException(
            status_code=500,
            detail="Invalid model prediction"
        )

    yield_prediction = max(prediction, 0.0)

    production = yield_prediction * request.area_ha

    if not np.isfinite(production):
        raise HTTPException(
            status_code=422,
            detail="Production value exceeds numerical limits"
        )

    return {
        "region": request.region,
        "province": request.province,
        "crop": request.crop,
        "climate_reference_year":
            request.climate_reference_year,
        "area_ha": request.area_ha,
        "predicted_yield_t_ha":
            round(yield_prediction, 4),
        "estimated_production_t":
            round(production, 4),
        "model_version": "1",
        "prediction_type": "historical_climate_scenario",
        "warning": "Academic estimate, not a validated farm forecast"
    }
