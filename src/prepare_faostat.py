from pathlib import Path
import pandas as pd
import numpy as np

source = Path("data/raw/faostat/morocco_agriculture.csv")
output = Path("data/processed/faostat_crops_national.csv")

df = pd.read_csv(source, encoding="utf-8")

print("=" * 70)
print("AGRI-PREDICT - FAOSTAT PREPARATION")
print("=" * 70)

print("\n1. ORIGINAL DATASET")
print("Rows:", len(df))

# Select crops with harvested area records
crop_ids = df.loc[
    (df["Element"] == "Area harvested")
    & (df["Unit"] == "ha"),
    "Item Code"
].unique()

# Select relevant indicators and units
mask = (
    ((df["Element"] == "Production") & (df["Unit"] == "t"))
    | ((df["Element"] == "Area harvested") & (df["Unit"] == "ha"))
    | ((df["Element"] == "Yield") & (df["Unit"] == "kg/ha"))
)

crops = df[mask & df["Item Code"].isin(crop_ids)].copy()

crops["Value"] = pd.to_numeric(
    crops["Value"], errors="coerce"
)

print("\n2. VEGETAL DATA")
print("Rows:", len(crops))
print("Items:", crops["Item"].nunique())
print("Missing values:", crops["Value"].isna().sum())
print("Negative values:", (crops["Value"] < 0).sum())

print("\n3. DATA QUALITY FLAGS")
print(crops["Flag"].value_counts(dropna=False).to_string())

# Keep quality information for auditing
crops.to_csv(
    "data/processed/faostat_crops_long.csv",
    index=False,
    encoding="utf-8-sig"
)

keys = ["Year", "Item Code", "Item", "Element"]

duplicates = crops[crops.duplicated(keys, keep=False)]

print("\n4. DUPLICATE KEYS")
print("Duplicate rows:", len(duplicates))

if not duplicates.empty:
    duplicates.to_csv(
        "data/quarantine/faostat_duplicate_keys.csv",
        index=False
    )
    raise ValueError("Duplicate keys require investigation")

# Convert indicators into separate columns
wide = crops.pivot(
    index=["Year", "Item Code", "Item"],
    columns="Element",
    values="Value"
).reset_index()

wide.columns.name = None

wide = wide.rename(columns={
    "Year": "year",
    "Item Code": "crop_id",
    "Item": "crop",
    "Production": "production_t",
    "Area harvested": "area_ha",
    "Yield": "yield_kg_ha"
})

wide["country"] = "Morocco"

print("\n5. MISSING VALUES BEFORE FILTERING")
print(wide.isna().sum().to_string())

# Isolate incomplete or invalid observations
valid_mask = (
    wide["area_ha"].gt(0)
    & wide["production_t"].ge(0)
    & wide["yield_kg_ha"].ge(0)
    & np.isfinite(wide["area_ha"])
    & np.isfinite(wide["production_t"])
    & np.isfinite(wide["yield_kg_ha"])
)

excluded = wide[~valid_mask].copy()
wide = wide[valid_mask].copy()

excluded.to_csv(
    "data/quarantine/faostat_incomplete.csv",
    index=False,
    encoding="utf-8-sig"
)

wide["yield_t_ha"] = wide["yield_kg_ha"] / 1000

wide["calculated_yield_t_ha"] = (
    wide["production_t"] / wide["area_ha"]
)

wide["yield_difference"] = (
    wide["yield_t_ha"] - wide["calculated_yield_t_ha"]
).abs()

wide = wide.sort_values(["crop", "year"])

wide.to_csv(output, index=False, encoding="utf-8-sig")

print("\n6. FINAL DATASET")
print("Dimensions:", wide.shape)
print("Excluded observations:", len(excluded))
print("Years:", wide["year"].min(), "-", wide["year"].max())
print("Unique crops:", wide["crop"].nunique())

print("\n7. OBSERVATIONS PER CROP")
print(wide["crop"].value_counts().to_string())

print("\n8. YIELD CONSISTENCY")
print(wide["yield_difference"].describe().to_string())

print("\n9. SAMPLE DATA")
print(wide.head(15).to_string(index=False))

print("\n10. SAVED FILE")
print(output)

print("\nPREPARATION COMPLETED")
