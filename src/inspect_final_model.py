import joblib
import pandas as pd
import numpy as np

bundle = joblib.load(
    "models/automl/flaml_best.joblib"
)

automl = bundle["model"]
preprocessor = bundle["preprocessor"]

model = automl.model.estimator

names = preprocessor.get_feature_names_out()

print("MODEL:", model)
print("\nMODEL PARAMETERS:")
print(model.get_params())

importance = pd.DataFrame({
    "feature": names,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=False)

print("\nTOP 25 FEATURES:")
print(importance.head(25).to_string(index=False))

print("\nUNUSED FEATURES:",
      (importance.importance == 0).sum())

print("USED FEATURES:",
      (importance.importance > 0).sum())

importance.to_csv(
    "reports/evaluation/flaml_feature_importance.csv",
    index=False
)

print("\nUNIQUE PREDICTIONS PER CROP:")

df = pd.read_csv(
    "reports/evaluation/test_predictions.csv"
)

print(df.groupby("crop").agg(
    records=("predicted_yield", "size"),
    unique_predictions=("predicted_yield", "nunique"),
    predicted_std=("predicted_yield", "std"),
    actual_std=("yield_t_ha", "std")
).round(4).to_string())

