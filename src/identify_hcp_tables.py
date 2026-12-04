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

print("=" * 70)
print("AGRI-PREDICT - AGRICULTURAL TABLES")
print("=" * 70)

print("\nFILE:", path.name)

for sheet in excel.sheet_names:

    df = pd.read_excel(
        excel,
        sheet_name=sheet,
        header=None
    )

    print("\n" + "-" * 60)
    print("SHEET:", sheet)
    print("DIMENSIONS:", df.shape)

    if "SOM" in sheet.upper():

        print(df.iloc[:, :2].dropna(how="all")
              .to_string(index=False, header=False))

    else:

        preview = df.iloc[:8, :5]

        print(preview.to_string(
            index=False,
            header=False
        ))

print("\nIDENTIFICATION COMPLETED")
