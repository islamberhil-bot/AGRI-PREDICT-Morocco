from pathlib import Path
import pandas as pd
import numpy as np
import joblib
import json

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

val = pd.read_csv(
    "data/processed/ml/validation.csv"
)

with open("models/feature_schema.json") as f:
    schema = json.load(f)

X = val[schema["features"]]

results = []

for name in ["RandomForest", "XGBoost", "CatBoost"]:

    model = joblib.load(
        f"models/{name}_best.joblib"
    )

    df = val.copy()

    df["prediction"] = np.maximum(
        model.predict(X), 0
    )

    df["absolute_error"] = abs(
        df["yield_t_ha"] - df["prediction"]
    )

    for crop, group in df.groupby("crop"):

        y = group["yield_t_ha"]
        pred = group["prediction"]

        results.append({
            "model": name,
            "crop": crop,
            "records": len(group),
            "mean_yield": y.mean(),
            "MAE": mean_absolute_error(y, pred),
            "RMSE": np.sqrt(
                mean_squared_error(y, pred)
            ),
            "R2": (
                r2_score(y, pred)
                if len(group) > 1 and y.nunique() > 1
                else np.nan
            )
        })

    df.sort_values(
        "absolute_error", ascending=False
    ).to_csv(
        f"reports/results/{name}_validation_errors.csv",
        index=False
    )

report = pd.DataFrame(results)

report.to_csv(
    "reports/results/performance_by_crop.csv",
    index=False
)

for name in report.model.unique():

    print("\nMODEL:", name)

    print(
        report[report.model == name]
        .drop(columns="model")
        .round(4)
        .to_string(index=False)
    )

print("\nDIAGNOSTIC COMPLETED")
