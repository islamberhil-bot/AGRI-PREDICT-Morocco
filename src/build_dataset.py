from pathlib import Path
import pandas as pd
import numpy as np

agri = pd.read_csv(
    "data/processed/hcp_provincial_extended.csv"
)

climate = pd.read_csv(
    "data/processed/climate_daily.csv",
    parse_dates=["date"]
)

print("AGRICULTURAL RECORDS:", len(agri))
print("CLIMATE RECORDS:", len(climate))

keys = ["region", "location_key", "date"]

assert not climate.duplicated(keys).any()

climate["month"] = climate.date.dt.month

climate["year"] = (
    climate.date.dt.year
    + (climate.month >= 9).astype(int)
)

climate["dry_day"] = (
    climate.PRECTOTCORR < 1
).astype(int)

climate["hot_day"] = (
    climate.T2M_MAX >= 35
).astype(int)

climate["frost_day"] = (
    climate.T2M_MIN < 0
).astype(int)

climate["rainy_day"] = (
    climate.PRECTOTCORR >= 1
).astype(int)

climate["season"] = np.select(
    [
        climate.month.isin([9,10,11,12]),
        climate.month.isin([1,2,3,4,5]),
        climate.month.isin([6,7,8])
    ],
    ["autumn", "growth", "summer"],
    default="unknown"
)

group_keys = ["region", "location_key", "year"]

annual = climate.groupby(group_keys).agg(
    climate_days=("date", "count"),
    rainfall_mm=("PRECTOTCORR", "sum"),
    temperature_mean=("T2M", "mean"),
    temperature_max=("T2M_MAX", "max"),
    temperature_min=("T2M_MIN", "min"),
    humidity_mean=("RH2M", "mean"),
    wind_mean=("WS2M", "mean"),
    solar_mean=("ALLSKY_SFC_SW_DWN", "mean"),
    dry_days=("dry_day", "sum"),
    rainy_days=("rainy_day", "sum"),
    hot_days=("hot_day", "sum"),
    frost_days=("frost_day", "sum")
).reset_index()

annual = annual[
    annual.climate_days.isin([365,366])
].copy()

seasonal = climate.groupby(
    group_keys + ["season"]
).agg(
    rainfall=("PRECTOTCORR", "sum"),
    temperature=("T2M", "mean"),
    humidity=("RH2M", "mean"),
    hot_days=("hot_day", "sum"),
    frost_days=("frost_day", "sum")
).unstack("season")

seasonal.columns = [
    f"{season}_{variable}"
    for variable, season in seasonal.columns
]

seasonal = seasonal.reset_index()

features = annual.merge(
    seasonal,
    on=group_keys,
    how="left",
    validate="one_to_one"
)

features.to_csv(
    "data/processed/climate_campaign_features.csv",
    index=False
)

dataset = agri.merge(
    features,
    on=group_keys,
    how="left",
    validate="many_to_one",
    indicator=True
)

unmatched = dataset[
    dataset["_merge"] != "both"
].copy()

unmatched.to_csv(
    "data/quarantine/agriculture_climate_unmatched.csv",
    index=False
)

dataset = dataset[
    dataset["_merge"] == "both"
].drop(columns="_merge")

coordinates = pd.read_csv(
    "data/metadata/hcp_province_coordinates.csv"
)

dataset = dataset.merge(
    coordinates[
        ["region", "location_key", "latitude", "longitude"]
    ],
    on=["region", "location_key"],
    how="left",
    validate="many_to_one"
)

dataset["yield_t_ha"] = (
    dataset["production_t"] / dataset["area_ha"]
)

dataset = dataset.sort_values(
    ["year", "region", "location_key", "crop"]
)

assert not dataset.duplicated(
    ["year", "region", "location_key", "crop"]
).any()

dataset.to_csv(
    "data/processed/agri_predict_dataset.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n" + "=" * 60)
print("FINAL DATASET SUMMARY")
print("=" * 60)

print("Shape:", dataset.shape)
print("Unmatched:", len(unmatched))
print("Cultures:", dataset.crop.nunique())
print("Provinces:", dataset.location_key.nunique())
print("Regions:", dataset.region.nunique())
print("Years:", sorted(dataset.year.unique()))

print("\nRECORDS PER CROP:")
print(dataset.crop.value_counts().to_string())

print("\nRECORDS PER YEAR:")
print(dataset.year.value_counts().sort_index().to_string())

print("\nMISSING VALUES:")
print(dataset.isna().sum().to_string())

print("\nFEATURES:")
print(dataset.columns.tolist())

print("\nDATASET CREATED SUCCESSFULLY")
