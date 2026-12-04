from pathlib import Path
import pandas as pd
import warnings
import sys
import re

sys.stdout.reconfigure(encoding="utf-8")

warnings.filterwarnings(
    "ignore",
    message="Unknown extension is not supported"
)

root = Path("data/raw/hcp")

files = sorted([
    f for f in root.rglob("*.xlsx")
    if "agriculture" in f.name.lower()
])

for path in files:

    print("\n" + "=" * 70)
    print("FILE:", path.name)
    print("=" * 70)

    excel = pd.ExcelFile(path, engine="openpyxl")

    print("SHEETS:", excel.sheet_names)

    for sheet in excel.sheet_names:

        match = re.fullmatch(
            r"AG,\s*(\d+)", sheet.strip(), re.I
        )

        if not match:
            continue

        number = int(match.group(1))

        if number not in [3, 4, 5, 6, 7, 8, 9, 10]:
            continue

        df = pd.read_excel(
            excel,
            sheet_name=sheet,
            header=None
        )

        print("\nSHEET:", sheet)
        print("DIMENSIONS:", df.shape)

        print(df.iloc[:12, :].to_string(
            index=True,
            header=False
        ))

print("\nCOMPARISON COMPLETED")
