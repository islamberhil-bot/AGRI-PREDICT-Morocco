from pathlib import Path
import pandas as pd
import numpy as np
import json
import joblib
import time
import mlflow

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from xgboost import XGBRegressor
from catboost import CatBoostRegressor

SEED = 42
TARGET = "yield_t_ha"

Path("models/optimized").mkdir(parents=True, exist_ok=True)

train = pd.read_csv("data/processed/ml/train.csv")
val = pd.read_csv("data/processed/ml/validation.csv")

with open("models/feature_schema.json") as f:
    schema = json.load(f)

CAT = schema["categorical"]
BASE = schema["features"]

# Historical features calculated without future data

def add_history(data, history):

    data = data.copy()

    groups = [
        (["crop"], "historical_crop"),
        (["region", "crop"], "historical_region_crop"),
        (
            ["region", "location_key", "crop"],
            "historical_province_crop"
        )
    ]

    for keys, name in groups:

        lookup = history.groupby(keys)[TARGET].median()

        data = data.merge(
            lookup.rename(name).reset_index(),
            on=keys,
            how="left",
            validate="many_to_one"
        )

    data["historical_province_crop"] = (
        data["historical_province_crop"]
        .fillna(data["historical_region_crop"])
    )

    data["historical_region_crop"] = (
        data["historical_region_crop"]
        .fillna(data["historical_crop"])
    )

    return data

parts = []

for year in sorted(train.year.unique()):

    current = train[train.year == year]
    history = train[train.year < year]

    parts.append(add_history(current, history))

train_new = pd.concat(parts, ignore_index=True)

val_new = add_history(val, train)

HIST = [
    "historical_crop",
    "historical_region_crop",
    "historical_province_crop"
]

FEATURES = BASE + HIST
NUM = [c for c in FEATURES if c not in CAT]

X_train = train_new[FEATURES].copy()
X_val = val_new[FEATURES].copy()

X_train[HIST] = X_train[HIST].fillna(-1)
X_val[HIST] = X_val[HIST].fillna(-1)

y_train = train_new[TARGET].to_numpy()
y_val = val_new[TARGET].to_numpy()

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("AGRI-PREDICT-Optimization")

def preprocessing():

    return ColumnTransformer([
        (
            "categories",
            OneHotEncoder(handle_unknown="ignore"),
            CAT
        ),
        ("numeric", "passthrough", NUM)
    ])

def create_model(name):

    if name == "RandomForest":

        estimator = RandomForestRegressor(
            n_estimators=500,
            max_depth=12,
            min_samples_leaf=5,
            max_features=0.8,
            random_state=SEED,
            n_jobs=-1
        )

    elif name == "XGBoost":

        estimator = XGBRegressor(
            n_estimators=500,
            max_depth=4,
            learning_rate=0.03,
            min_child_weight=5,
            reg_alpha=0.5,
            reg_lambda=5,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="reg:squarederror",
            tree_method="hist",
            random_state=SEED,
            n_jobs=-1
        )

    else:

        return CatBoostRegressor(
            iterations=800,
            depth=6,
            learning_rate=0.03,
            l2_leaf_reg=10,
            random_strength=2,
            cat_features=CAT,
            random_seed=SEED,
            verbose=False,
            allow_writing_files=False
        )

    return Pipeline([
        ("preprocessing", preprocessing()),
        ("model", estimator)
    ])

scales = train.groupby("crop")[TARGET].median()
scales = scales.clip(lower=0.1)

def evaluate(y, pred, crops):

    pred = np.maximum(pred, 0)

    errors = pd.DataFrame({
        "crop": np.asarray(crops),
        "error": np.abs(y - pred)
    })

    crop_mae = errors.groupby("crop").error.mean()

    normalized_mae = (
        crop_mae / scales.reindex(crop_mae.index)
    ).mean()

    return {
        "r2": float(r2_score(y, pred)),
        "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(np.sqrt(
            mean_squared_error(y, pred)
        )),
        "macro_normalized_mae": float(normalized_mae)
    }

results = []

for name in ["RandomForest", "XGBoost", "CatBoost"]:

    for transform in ["original", "log1p"]:

        run_name = f"{name}_{transform}_optimized"

        print("\nTRAINING:", run_name, flush=True)

        model = create_model(name)

        target = (
            np.log1p(y_train)
            if transform == "log1p"
            else y_train
        )

        with mlflow.start_run(run_name=run_name) as run:

            start = time.perf_counter()

            model.fit(X_train, target)

            duration = time.perf_counter() - start

            pred_train = model.predict(X_train)
            pred_val = model.predict(X_val)

            if transform == "log1p":

                pred_train = np.expm1(pred_train)
                pred_val = np.expm1(pred_val)

            train_metrics = evaluate(
                y_train, pred_train, train_new.crop
            )

            val_metrics = evaluate(
                y_val, pred_val, val_new.crop
            )

            result = {
                "model": name,
                "transform": transform,
                "train_r2": train_metrics["r2"],
                "val_r2": val_metrics["r2"],
                "val_mae": val_metrics["mae"],
                "val_rmse": val_metrics["rmse"],
                "macro_normalized_mae":
                    val_metrics["macro_normalized_mae"],
                "train_seconds": duration
            }

            mlflow.log_params({
                "algorithm": name,
                "target_transform": transform,
                "features": len(FEATURES),
                "historical_features": True
            })

            mlflow.log_metrics({
                k: v for k, v in result.items()
                if isinstance(v, (int, float))
            })

            path = f"models/optimized/{run_name}.joblib"

            joblib.dump({
                "model": model,
                "transform": transform,
                "features": FEATURES,
                "historical_features": HIST,
                "training_history": train[
                    ["year", "region", "location_key",
                     "crop", TARGET]
                ]
            }, path)

            mlflow.log_artifact(path)

            results.append(result)

            print("Train R2:", round(result["train_r2"], 4))
            print("Validation R2:", round(result["val_r2"], 4))
            print("Validation MAE:", round(result["val_mae"], 4))
            print("Validation RMSE:", round(result["val_rmse"], 4))

ranking = pd.DataFrame(results).sort_values("val_rmse")

ranking.to_csv(
    "reports/results/optimized_leaderboard.csv",
    index=False
)

# Compare previous models using the same metrics

previous = []

for name in ["RandomForest", "XGBoost", "CatBoost"]:

    model = joblib.load(f"models/{name}_best.joblib")

    pred = model.predict(val[BASE])

    m = evaluate(val[TARGET].to_numpy(), pred, val.crop)

    previous.append({
        "model": name,
        "version": "previous",
        **m
    })

comparison = pd.DataFrame(previous)

comparison.to_csv(
    "reports/results/previous_model_metrics.csv",
    index=False
)

print("\nPREVIOUS MODELS:")
print(comparison.round(4).to_string(index=False))

print("\nOPTIMIZED LEADERBOARD:")
print(ranking.round(4).to_string(index=False))

print("\nOPTIMIZATION COMPLETED")
