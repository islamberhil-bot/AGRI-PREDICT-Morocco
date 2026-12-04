from pathlib import Path
import pandas as pd
import numpy as np
import sys

sys.stdout.reconfigure(encoding="utf-8")

df = pd.read_csv(
    "data/processed/hcp_crops_provincial.csv"
)

regional = pd.read_csv(
    "data/processed/hcp_crops_regional.csv"
)

long = pd.read_csv(
    "data/processed/hcp_agriculture_long.csv"
)

issues = pd.read_csv(
    "data/quarantine/hcp_extraction_issues.csv"
)

print("=" * 70)
print("AGRI-PREDICT - HCP QUALITY VALIDATION")
print("=" * 70)

print("\n1. DATASET DIMENSIONS")
print("Provincial:", df.shape)
print("Regional:", regional.shape)

print("\n2. GEOGRAPHICAL COVERAGE")

locations = long[
    long["geo_level"] == "province"
][[
    "region", "location_key", "location"
]].drop_duplicates()

locations = locations.sort_values(
    ["region", "location_key"]
)

print(locations.to_string(index=False))

locations.to_csv(
    "data/metadata/hcp_province_catalog.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n3. PROVINCES PER REGION")

print(
    df.groupby("region")["location_key"]
    .nunique().to_string()
)

print("\n4. PROVINCES WITH MULTIPLE REGIONS")

geo = df.groupby(
    "location_key"
)["region"].nunique()

print(geo[geo > 1].to_string())

print("\n5. MISSING VALUES")
print(df.isna().sum().to_string())

print("\n6. DUPLICATE KEYS")

keys = ["year", "region", "location_key", "crop"]

print("Duplicates:", df.duplicated(keys).sum())

print("\n7. INVALID VALUES")

print("Invalid areas:", (df["area_ha"] <= 0).sum())
print("Negative production:", (df["production_t"] < 0).sum())
print("Zero production:", (df["production_t"] == 0).sum())
print("Negative yield:", (df["yield_t_ha"] < 0).sum())
print("Infinite yield:", np.isinf(df["yield_t_ha"]).sum())

print("\n8. YIELD QUANTILES BY CROP")

print(
    df.groupby("crop")["yield_t_ha"]
    .quantile([0, 0.25, 0.5, 0.75, 0.95, 0.99, 1])
    .unstack()
    .round(3)
    .to_string()
)

print("\n9. POTENTIAL OUTLIERS")

q1 = df.groupby("crop")["yield_t_ha"].transform(
    lambda x: x.quantile(0.25)
)

q3 = df.groupby("crop")["yield_t_ha"].transform(
    lambda x: x.quantile(0.75)
)

iqr = q3 - q1

df["potential_outlier"] = (
    df["yield_t_ha"] > q3 + 1.5 * iqr
)

outliers = df[df["potential_outlier"]].copy()

print("Potential outliers:", len(outliers))

print(
    outliers.sort_values(
        "yield_t_ha", ascending=False
    ).head(20).to_string(index=False)
)

outliers.to_csv(
    "data/quarantine/hcp_yield_review.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n10. EXTRACTION ISSUES")

print(issues["reason"].value_counts().to_string())

print("\nRAW INVALID VALUES:")
print(
    issues["raw_value"]
    .value_counts(dropna=False)
    .head(20)
    .to_string()
)

print("\n11. TEMPORAL COVERAGE")

coverage = df.groupby(
    ["region", "location_key", "crop"]
)["year"].nunique().reset_index(
    name="available_years"
)

print(
    coverage["available_years"]
    .value_counts()
    .sort_index()
    .to_string()
)

coverage.to_csv(
    "data/metadata/hcp_temporal_coverage.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nVALIDATION COMPLETED")
