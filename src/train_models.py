from pathlib import Path
import time
import json
import numpy as np
import pandas as pd
import joblib
import mlflow
import mlflow.sklearn
import mlflow.xgboost
import mlflow.catboost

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

Path("models").mkdir(exist_ok=True)
Path("reports/results").mkdir(parents=True, exist_ok=True)

train = pd.read_csv("data/processed/ml/train.csv")
val = pd.read_csv("data/processed/ml/validation.csv")

TARGET = "yield_t_ha"

CAT = ["region", "location_key", "crop"]

NUM = [
    "year",
    "climate_days",
    "rainfall_mm",
    "temperature_mean",
    "temperature_max",
    "temperature_min",
    "humidity_mean",
    "wind_mean",
    "solar_mean",
    "dry_days",
    "rainy_days",
    "hot_days",
    "frost_days",
    "autumn_rainfall",
    "growth_rainfall",
    "summer_rainfall",
    "autumn_temperature",
    "growth_temperature",
    "summer_temperature",
    "autumn_humidity",
    "growth_humidity",
    "summer_humidity",
    "autumn_hot_days",
    "growth_hot_days",
    "summer_hot_days",
    "autumn_frost_days",
    "growth_frost_days",
    "summer_frost_days",
    "latitude",
    "longitude"
]

FEATURES = CAT + NUM

X_train = train[FEATURES].copy()
y_train = train[TARGET]

X_val = val[FEATURES].copy()
y_val = val[TARGET]

assert X_train.shape[1] == 33
assert X_val.shape[1] == 33
assert not X_train.isna().any().any()
assert not X_val.isna().any().any()

print("TRAIN:", X_train.shape)
print("VALIDATION:", X_val.shape)

mlflow.set_tracking_uri(
    "sqlite:///mlflow.db"
)

mlflow.set_experiment(
    "AGRI-PREDICT-Morocco"
)

def preprocess():
    return ColumnTransformer([
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            CAT
        ),
        ("numeric", "passthrough", NUM)
    ])

def metrics(y, pred):

    pred = np.maximum(pred, 0)

    return {
        "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(np.sqrt(mean_squared_error(y, pred))),
        "r2": float(r2_score(y, pred))
    }

configs = {
    "RandomForest": [
        {
            "n_estimators": 300,
            "max_depth": 12,
            "min_samples_leaf": 2
        },
        {
            "n_estimators": 500,
            "max_depth": 20,
            "min_samples_leaf": 2
        },
        {
            "n_estimators": 500,
            "max_depth": None,
            "min_samples_leaf": 4
        }
    ],

    "XGBoost": [
        {
            "n_estimators": 300,
            "max_depth": 4,
            "learning_rate": 0.05
        },
        {
            "n_estimators": 500,
            "max_depth": 6,
            "learning_rate": 0.03
        },
        {
            "n_estimators": 500,
            "max_depth": 8,
            "learning_rate": 0.03
        }
    ],

    "CatBoost": [
        {
            "iterations": 500,
            "depth": 4,
            "learning_rate": 0.05
        },
        {
            "iterations": 700,
            "depth": 6,
            "learning_rate": 0.03
        },
        {
            "iterations": 1000,
            "depth": 8,
            "learning_rate": 0.03
        }
    ]
}

results = []
best_models = {}

for name, configurations in configs.items():

    best_rmse = float("inf")

    for index, params in enumerate(configurations, 1):

        run_name = f"{name}_config_{index}"

        print("\n" + "=" * 60)
        print("TRAINING:", run_name, flush=True)
        print("PARAMETERS:", params)

        if name == "RandomForest":

            estimator = RandomForestRegressor(
                **params,
                random_state=SEED,
                n_jobs=-1
            )

        elif name == "XGBoost":

            estimator = XGBRegressor(
                **params,
                objective="reg:squarederror",
                subsample=0.85,
                colsample_bytree=0.85,
                random_state=SEED,
                n_jobs=-1,
                tree_method="hist"
            )

        else:

            estimator = CatBoostRegressor(
                **params,
                cat_features=CAT,
                loss_function="RMSE",
                random_seed=SEED,
                verbose=False,
                allow_writing_files=False
            )

        if name == "CatBoost":
            model = estimator
        else:
            model = Pipeline([
                ("preprocessing", preprocess()),
                ("model", estimator)
            ])

        with mlflow.start_run(run_name=run_name) as run:

            mlflow.log_param("algorithm", name)
            mlflow.log_params(params)
            mlflow.log_param("features", len(FEATURES))

            start = time.perf_counter()

            model.fit(X_train, y_train)

            train_seconds = time.perf_counter() - start

            start = time.perf_counter()

            val_pred = model.predict(X_val)

            prediction_seconds = time.perf_counter() - start

            train_pred = model.predict(X_train)

            train_metrics = metrics(y_train, train_pred)
            val_metrics = metrics(y_val, val_pred)

            report = {
                "model": name,
                "configuration": index,
                "run_id": run.info.run_id,
                "train_r2": train_metrics["r2"],
                "val_r2": val_metrics["r2"],
                "val_mae": val_metrics["mae"],
                "val_rmse": val_metrics["rmse"],
                "train_seconds": train_seconds,
                "prediction_seconds": prediction_seconds
            }

            mlflow.log_metrics({
                k: v for k, v in report.items()
                if isinstance(v, (int, float))
            })

            results.append(report)

            print("Train R2:", round(train_metrics["r2"], 4))
            print("Validation R2:", round(val_metrics["r2"], 4))
            print("Validation MAE:", round(val_metrics["mae"], 4))
            print("Validation RMSE:", round(val_metrics["rmse"], 4))
            print("Training seconds:", round(train_seconds, 2))

            if val_metrics["rmse"] < best_rmse:

                best_rmse = val_metrics["rmse"]

                model_path = f"models/{name}_best.joblib"

                joblib.dump(model, model_path)

                best_models[name] = {
                    "configuration": index,
                    "parameters": params,
                    "validation": val_metrics,
                    "run_id": run.info.run_id,
                    "path": model_path
                }

                mlflow.log_artifact(model_path)

                print("NEW BEST CONFIGURATION SAVED")

ranking = pd.DataFrame(results).sort_values("val_rmse")

ranking.to_csv(
    "reports/results/ml_experiments.csv",
    index=False
)

leaderboard = ranking.drop_duplicates(
    "model", keep="first"
)

leaderboard.to_csv(
    "reports/results/ml_leaderboard.csv",
    index=False
)

with open("models/best_configurations.json", "w") as f:
    json.dump(best_models, f, indent=4)

with open("models/feature_schema.json", "w") as f:
    json.dump({
        "features": FEATURES,
        "categorical": CAT,
        "numeric": NUM,
        "target": TARGET
    }, f, indent=4)

print("\n" + "=" * 60)
print("FINAL VALIDATION LEADERBOARD")
print("=" * 60)

print(leaderboard.drop(
    columns="run_id"
).round(4).to_string(index=False))

winner = leaderboard.iloc[0]

print("\nBEST VALIDATION MODEL:", winner["model"])
print("BEST R2:", round(winner["val_r2"], 4))
print("BEST RMSE:", round(winner["val_rmse"], 4))

print("\nTRAINING COMPLETED SUCCESSFULLY")
