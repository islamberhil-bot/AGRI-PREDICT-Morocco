from pathlib import Path
import pandas as pd
import numpy as np
import joblib
import json
import mlflow
import matplotlib.pyplot as plt
import seaborn as sns
import time

from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error
)

OUTPUT = Path("reports/evaluation")
OUTPUT.mkdir(parents=True, exist_ok=True)

test = pd.read_csv("data/processed/ml/test.csv")
train = pd.read_csv("data/processed/ml/train.csv")

bundle = joblib.load("models/automl/flaml_best.joblib")

model = bundle["model"]
preprocessor = bundle["preprocessor"]
features = bundle["features"]

assert len(test) == 732
assert test.year.min() == 2023
assert test.year.max() == 2024

X_test = preprocessor.transform(test[features])
y_test = test["yield_t_ha"].to_numpy()

start = time.perf_counter()

pred = np.maximum(model.predict(X_test), 0)

duration = time.perf_counter() - start

def metrics(y, p):
    return {
        "r2": float(r2_score(y, p)),
        "mae": float(mean_absolute_error(y, p)),
        "rmse": float(np.sqrt(mean_squared_error(y, p)))
    }

results = metrics(y_test, pred)

# Historical reference calculated from training data only

crop_median = train.groupby("crop")["yield_t_ha"].median()

baseline = test["crop"].map(crop_median)
baseline = baseline.fillna(train.yield_t_ha.median())

baseline_results = metrics(y_test, baseline)

print("\nFINAL TEST RESULTS")
print("=" * 60)

print("MODEL:", model.best_estimator)
print("TEST RECORDS:", len(test))
print("R2:", round(results["r2"], 4))
print("MAE:", round(results["mae"], 4))
print("RMSE:", round(results["rmse"], 4))
print("PREDICTION SECONDS:", round(duration, 6))

print("\nHISTORICAL BASELINE:")
print(baseline_results)

# Save predictions

test["predicted_yield"] = pred
test["baseline_yield"] = baseline

test["residual"] = (
    test["yield_t_ha"] - test["predicted_yield"]
)

test["absolute_error"] = test["residual"].abs()

test.to_csv(
    OUTPUT / "test_predictions.csv",
    index=False
)

# Evaluate performance per crop

rows = []

for crop, group in test.groupby("crop"):

    y = group["yield_t_ha"]
    p = group["predicted_yield"]

    rows.append({
        "crop": crop,
        "records": len(group),
        "mean_yield": y.mean(),
        "mae": mean_absolute_error(y, p),
        "rmse": np.sqrt(mean_squared_error(y, p)),
        "r2": (
            r2_score(y, p)
            if len(group) > 1 and y.nunique() > 1
            else np.nan
        )
    })

report = pd.DataFrame(rows)

report.to_csv(
    OUTPUT / "test_performance_by_crop.csv",
    index=False
)

print("\nPERFORMANCE BY CROP:")
print(report.round(4).to_string(index=False))

# Compare validation and test

comparison = pd.DataFrame([
    {
        "dataset": "Validation",
        "r2": 0.7986514746524737,
        "mae": 1.437421683614939,
        "rmse": 4.048305699396449
    },
    {
        "dataset": "Test",
        **results
    },
    {
        "dataset": "Historical baseline - Test",
        **baseline_results
    }
])

comparison.to_csv(
    OUTPUT / "final_comparison.csv",
    index=False
)

print("\nFINAL COMPARISON:")
print(comparison.round(4).to_string(index=False))

# Visualizations

sns.set_theme(style="whitegrid")

plt.figure(figsize=(9, 7))
sns.scatterplot(data=test,
                x="yield_t_ha",
                y="predicted_yield",
                hue="crop",
                alpha=0.7)

limit = max(y_test.max(), pred.max())
plt.plot([0, limit], [0, limit], "--", color="black")
plt.xlabel("Actual yield (t/ha)")
plt.ylabel("Predicted yield (t/ha)")
plt.title("Actual vs predicted agricultural yield")
plt.legend(bbox_to_anchor=(1.02, 1))
plt.tight_layout()
plt.savefig(OUTPUT / "01_actual_vs_predicted.png", dpi=180)
plt.close()

plt.figure(figsize=(10, 6))
sns.histplot(test["residual"], bins=40, kde=True)
plt.axvline(0, linestyle="--", color="black")
plt.title("Prediction residual distribution")
plt.tight_layout()
plt.savefig(OUTPUT / "02_residual_distribution.png", dpi=180)
plt.close()

plt.figure(figsize=(10, 7))
sns.barplot(data=report.sort_values("mae"),
            x="mae", y="crop")
plt.title("Mean absolute error by crop")
plt.xlabel("MAE (t/ha)")
plt.tight_layout()
plt.savefig(OUTPUT / "03_mae_by_crop.png", dpi=180)
plt.close()

# MLflow tracking

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("AGRI-PREDICT-Final-Evaluation")

with mlflow.start_run(run_name="FLAML_Final_Test"):

    mlflow.log_param("algorithm", model.best_estimator)
    mlflow.log_param("test_records", len(test))
    mlflow.log_param("test_years", "2023-2024")

    mlflow.log_metrics({
        "test_r2": results["r2"],
        "test_mae": results["mae"],
        "test_rmse": results["rmse"],
        "baseline_r2": baseline_results["r2"],
        "baseline_rmse": baseline_results["rmse"],
        "prediction_seconds": duration
    })

    mlflow.log_artifacts(str(OUTPUT))

with open(OUTPUT / "final_metrics.json", "w") as f:
    json.dump(results, f, indent=4)

print("\nFINAL EVALUATION COMPLETED")
