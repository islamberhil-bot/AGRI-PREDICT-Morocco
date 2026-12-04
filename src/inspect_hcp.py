from pathlib import Path
import pandas as pd
import sys

sys.stdout.reconfigure(encoding="utf-8")

root = Path("data/raw/hcp")

prefixes = ["1.", "3.", "5.", "23."]

files = [
    f for f in root.rglob("*.xlsx")
    if any(f.name.startswith(p) for p in prefixes)
]

print("=" * 70)
print("AGRI-PREDICT - HCP DATA INSPECTION")
print("=" * 70)

print("Relevant files:", len(files))

inventory = []

for path in files:

    print("\n" + "=" * 70)
    print("FILE:", path.name)
    print("=" * 70)

    excel = pd.ExcelFile(path, engine="openpyxl")

    print("Number of sheets:", len(excel.sheet_names))

    for sheet in excel.sheet_names:

        df = pd.read_excel(
            excel,
            sheet_name=sheet,
            header=None
        )

        print("\nSHEET:", sheet)
        print("Dimensions:", df.shape)

        preview = df.dropna(how="all").head(12)

        print(preview.to_string(
            index=False,
            header=False
        ))

        inventory.append({
            "file": str(path),
            "sheet": sheet,
            "rows": df.shape[0],
            "columns": df.shape[1],
            "non_empty_cells": int(
                df.notna().sum().sum()
            )
        })

pd.DataFrame(inventory).to_csv(
    "data/metadata/hcp_inventory.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nTOTAL SHEETS:", len(inventory))
print("INVENTORY SAVED")
print("INSPECTION COMPLETED")
