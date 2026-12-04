from pathlib import Path
import pandas as pd
import numpy as np

path = Path("data/raw/agriculture/production_vegetale_2010_2022.xlsx")

df = pd.read_excel(path)
df.columns = ["campaign", "sector", "crop", "indicator", "value"]

print("=" * 70)
print("AGRI-PREDICT MOROCCO - DATA QUALITY AUDIT")
print("=" * 70)

print("\n1. DATASET DIMENSIONS")
print(df.shape)

print("\n2. CAMPAIGNS")
print(sorted(df["campaign"].astype(str).unique()))
print("Total:", df["campaign"].nunique())

print("\n3. AGRICULTURAL SECTORS")
print(df["sector"].value_counts().to_string())

print("\n4. CROP TYPES")
print("Total unique crops:", df["crop"].nunique())
print(df["crop"].value_counts().to_string())

print("\n5. AVAILABLE INDICATORS")
print(df["indicator"].value_counts().to_string())

print("\n6. DATA TYPES")
print(df.dtypes)

print("\n7. MISSING VALUES")
print(df.isna().sum())

print("\n8. EXACT DUPLICATES")
print("Duplicates:", df.duplicated().sum())

print("\n9. DUPLICATE OBSERVATION KEYS")
keys = ["campaign", "sector", "crop", "indicator"]
duplicates = df[df.duplicated(subset=keys, keep=False)]
print("Rows with duplicate keys:", len(duplicates))
print(duplicates.head(20).to_string(index=False))

print("\n10. NUMERICAL QUALITY")
values = pd.to_numeric(df["value"], errors="coerce")
print("Invalid numerical values:", values.isna().sum())
print("Negative values:", (values < 0).sum())
print("Zero values:", (values == 0).sum())
print("Infinite values:", np.isinf(values).sum())
print(values.describe())

print("\n11. OBSERVATIONS PER CAMPAIGN")
print(df.groupby("campaign").size().to_string())

print("\n12. INDICATORS PER CAMPAIGN")
print(pd.crosstab(df["campaign"], df["indicator"]).to_string())

print("\n13. POTENTIAL AGRICULTURAL OBSERVATIONS")
print(
    df[["campaign", "sector", "crop"]]
    .drop_duplicates()
    .shape[0]
)

print("\nAUDIT COMPLETED")
