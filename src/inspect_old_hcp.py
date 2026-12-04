from pathlib import Path
import pandas as pd
import re
import unicodedata
import warnings
import sys

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

root = Path("data/raw/hcp")

inventory = pd.read_csv(
    "data/metadata/hcp_historical_inventory.csv"
)

recognized = set(inventory["file"])

files = [
    f for f in root.rglob("*")
    if f.is_file()
    and "agriculture" in f.name.lower()
    and f.suffix.lower() in [".xls", ".xlsx"]
    and f.name not in recognized
]

def normalize(text):
    text = unicodedata.normalize("NFKD", str(text))
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    ).lower()

print("Unrecognized workbooks:", len(files))

for path in files:

    print("\n" + "=" * 70)
    print("FILE:", path.name)
    print("=" * 70)

    engine = (
        "xlrd" if path.suffix.lower() == ".xls"
        else "openpyxl"
    )

    with pd.ExcelFile(path, engine=engine) as excel:

        print("ALL SHEETS:", excel.sheet_names)

        for sheet in excel.sheet_names:

            df = pd.read_excel(
                excel,
                sheet_name=sheet,
                header=None,
                nrows=15
            )

            text = normalize(" ".join(
                str(v)
                for v in df.to_numpy().ravel()
                if pd.notna(v)
            ))

            if (
                ("cereales" in text or "legumineuses" in text)
                and ("region" in text or "province" in text)
                and ("superficie" in text or "production" in text)
            ):

                print("\nSHEET:", sheet)

                print(df.iloc[:12, :].to_string(
                    index=True,
                    header=False
                ))

print("\nOLD HCP INSPECTION COMPLETED")
