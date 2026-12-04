from pathlib import Path
import pandas as pd
import numpy as np

df = pd.read_csv(
    "data/processed/agri_predict_dataset.csv"
)

OUTPUT = Path("data/processed/ml")
OUTPUT.mkdir(parents=True, exist_ok=True)

target = "yield_t_ha"

excluded = [
    "production_t",
    "campaign",
    "geo_level",
    "source",
    "area_ha"
]

features = [
    col for col in df.columns
    if col not in excluded + [target]
]

categorical = [
    "region",
    "location_key",
    "crop"
]

numeric = [
    col for col in features
    if col not in categorical
]

assert not df.duplicated(
    ["year", "region", "location_key", "crop"]
).any()

assert df[target].notna().all()
assert np.isfinite(df[target]).all()
assert (df[target] >= 0).all()

train = df[df.year <= 2020].copy()

validation = df[
    df.year.between(2021, 2022)
].copy()

test = df[
    df.year.between(2023, 2024)
].copy()

for name, split in [
    ("train", train),
    ("validation", validation),
    ("test", test)
]:

    split[features + [target]].to_csv(
        OUTPUT / f"{name}.csv",
        index=False
    )

    print(name.upper(), split.shape)

print("\nTARGET:", target)

print("\nCATEGORICAL FEATURES:")
print(categorical)

print("\nNUMERICAL FEATURES:")
print(numeric)

print("\nTOTAL FEATURES:", len(features))

print("\nMISSING INPUT VALUES:")
print(df[features].isna().sum().to_string())

print("\nUNSEEN CROPS IN VALIDATION:")
print(set(validation.crop) - set(train.crop))

print("\nUNSEEN CROPS IN TEST:")
print(set(test.crop) - set(train.crop))

print("\nML DATA PREPARATION COMPLETED")
