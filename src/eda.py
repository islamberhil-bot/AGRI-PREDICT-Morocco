from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

OUTPUT = Path("reports/eda")
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    "data/processed/agri_predict_dataset.csv"
)

sns.set_theme(style="whitegrid")

print("=" * 60)
print("AGRI-PREDICT - EXPLORATORY DATA ANALYSIS")
print("=" * 60)

print("\nDATASET SHAPE:", df.shape)
print("CROPS:", df.crop.nunique())
print("PROVINCES:", df.location_key.nunique())
print("REGIONS:", df.region.nunique())
print("YEARS:", sorted(df.year.unique()))

print("\nMISSING VALUES:")
print(df.isna().sum().to_string())

print("\nDUPLICATES:")
print(df.duplicated(
    ["year", "region", "location_key", "crop"]
).sum())

print("\nSTATISTICS PER CROP:")

stats = df.groupby("crop").agg(
    records=("yield_t_ha", "count"),
    mean_yield=("yield_t_ha", "mean"),
    median_yield=("yield_t_ha", "median"),
    min_yield=("yield_t_ha", "min"),
    max_yield=("yield_t_ha", "max")
).round(3)

print(stats.to_string())

stats.to_csv(OUTPUT / "crop_statistics.csv")

# 1. Number of observations per crop

plt.figure(figsize=(12, 7))

sns.countplot(
    data=df,
    y="crop",
    order=df.crop.value_counts().index,
    color="steelblue"
)

plt.title("Number of observations per crop")
plt.tight_layout()
plt.savefig(OUTPUT / "01_crop_distribution.png", dpi=150)
plt.close()

# 2. Yield distributions

plt.figure(figsize=(14, 8))

sns.boxplot(
    data=df,
    x="yield_t_ha",
    y="crop"
)

plt.title("Yield distribution by crop")
plt.xlabel("Yield (tonnes/hectare)")
plt.tight_layout()
plt.savefig(OUTPUT / "02_yield_distribution.png", dpi=150)
plt.close()

# 3. Annual yield trends

trends = df.groupby(
    ["year", "crop"]
)["yield_t_ha"].median().reset_index()

plt.figure(figsize=(14, 8))

sns.lineplot(
    data=trends,
    x="year",
    y="yield_t_ha",
    hue="crop",
    marker="o"
)

plt.title("Median agricultural yield over time")
plt.ylabel("Yield (tonnes/hectare)")
plt.legend(bbox_to_anchor=(1.02, 1))
plt.tight_layout()
plt.savefig(OUTPUT / "03_yield_evolution.png", dpi=150)
plt.close()

# 4. Rainfall and yield by crop

g = sns.FacetGrid(
    df,
    col="crop",
    col_wrap=4,
    sharey=False,
    height=3
)

g.map_dataframe(
    sns.scatterplot,
    x="rainfall_mm",
    y="yield_t_ha",
    alpha=0.6
)

g.set_axis_labels("Rainfall (mm)", "Yield (t/ha)")
g.figure.tight_layout()
g.savefig(OUTPUT / "04_rainfall_vs_yield.png", dpi=150)
plt.close("all")

# 5. Temperature and yield by crop

g = sns.FacetGrid(
    df,
    col="crop",
    col_wrap=4,
    sharey=False,
    height=3
)

g.map_dataframe(
    sns.scatterplot,
    x="temperature_mean",
    y="yield_t_ha",
    alpha=0.6
)

g.set_axis_labels("Temperature (C)", "Yield (t/ha)")
g.figure.tight_layout()
g.savefig(OUTPUT / "05_temperature_vs_yield.png", dpi=150)
plt.close("all")

# 6. Climate correlations

features = [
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
    "frost_days"
]

corr = df[features].corr()

plt.figure(figsize=(12, 10))

sns.heatmap(
    corr,
    annot=True,
    fmt=".2f",
    cmap="coolwarm",
    center=0
)

plt.title("Climate feature correlations")
plt.tight_layout()
plt.savefig(OUTPUT / "06_correlation_matrix.png", dpi=150)
plt.close()

# 7. Correlations with yield per crop

correlations = df.groupby("crop")[
    features + ["yield_t_ha"]
].corr()

target_corr = correlations.xs(
    "yield_t_ha", level=1
)[features]

target_corr.to_csv(
    OUTPUT / "climate_yield_correlations.csv"
)

plt.figure(figsize=(14, 9))

sns.heatmap(
    target_corr,
    annot=True,
    fmt=".2f",
    cmap="coolwarm",
    center=0
)

plt.title("Climate and yield correlations by crop")
plt.tight_layout()
plt.savefig(OUTPUT / "07_crop_climate_correlations.png", dpi=150)
plt.close()

# 8. Potential outliers

q1 = df.groupby("crop")["yield_t_ha"].transform(
    lambda x: x.quantile(0.25)
)

q3 = df.groupby("crop")["yield_t_ha"].transform(
    lambda x: x.quantile(0.75)
)

outliers = df[
    df.yield_t_ha > q3 + 1.5 * (q3 - q1)
]

outliers.to_csv(
    OUTPUT / "potential_outliers.csv",
    index=False
)

print("\nPOTENTIAL OUTLIERS:", len(outliers))

print("\nRECORDS PER YEAR:")
print(df.year.value_counts().sort_index())

print("\nCHRONOLOGICAL SPLIT:")

print("Train:", len(df[df.year <= 2020]))
print("Validation:", len(df[df.year.between(2021, 2022)]))
print("Test:", len(df[df.year.between(2023, 2024)]))

print("\nEDA COMPLETED SUCCESSFULLY")
