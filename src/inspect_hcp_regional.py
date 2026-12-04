from pathlib import Path
import pandas as pd
import warnings
import sys

sys.stdout.reconfigure(encoding="utf-8")

warnings.filterwarnings(
    "ignore",
    message="Unknown extension is not supported"
)

root = Path("data/raw/hcp")

path = next(root.rglob("3. Agriculture*.xlsx"))

excel = pd.ExcelFile(path, engine="openpyxl")

targets = [
    "AG,3",
    "AG,4",
    "AG,5",
    "AG,6",
    "AG,7",
    "AG,8",
    "AG,9",
    "AG,10",
    "AG,15"
]

print("=" * 70)
print("AGRI-PREDICT - REGIONAL AGRICULTURAL DATA")
print("=" * 70)

for sheet in excel.sheet_names:

    if sheet.strip() not in targets:
        continue

    df = pd.read_excel(
        excel,
        sheet_name=sheet,
        header=None
    )

    print("\n" + "=" * 70)
    print("SHEET:", sheet)
    print("SHAPE:", df.shape)
    print("=" * 70)

    print(df.iloc[:, :5].to_string(
        index=True,
        header=True
    ))

print("\nREGIONAL INSPECTION COMPLETED")
