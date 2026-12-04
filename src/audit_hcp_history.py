from pathlib import Path
import pandas as pd
import warnings
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

warnings.filterwarnings(
    "ignore",
    message="Unknown extension is not supported"
)

root = Path("data/raw/hcp")

files = sorted(
    f for f in root.rglob("*")
    if f.is_file()
    and "agriculture" in f.name.lower()
    and f.suffix.lower() in [".xls", ".xlsx"]
)

inventory = []
errors = []

print("=" * 70)
print("AGRI-PREDICT - HCP HISTORICAL AUDIT")
print("=" * 70)

print("Workbooks:", len(files))

for path in files:

    print("\n" + "=" * 70)
    print("FILE:", path.name)
    print("=" * 70)

    engine = (
        "xlrd"
        if path.suffix.lower() == ".xls"
        else "openpyxl"
    )

    try:
        excel = pd.ExcelFile(path, engine=engine)

        print("Engine:", engine)
        print("Sheets:", len(excel.sheet_names))

        for sheet in excel.sheet_names:

            match = re.fullmatch(
                r"AG\s*[,.\-_ ]\s*(\d+)",
                sheet.strip(),
                re.I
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

            headers = df.head(12)

            text = " ".join(
                str(v)
                for row in headers.values
                for v in row
                if pd.notna(v)
            )

            campaigns = set()

            for a, b in re.findall(
                r"(20\d{2})\s*[-/]\s*(20\d{2})",
                text
            ):
                start, end = sorted([int(a), int(b)])

                if end == start + 1:
                    campaigns.add(f"{start}/{end}")

            campaigns = sorted(campaigns)

            print("\nSHEET:", sheet)
            print("Dimensions:", df.shape)
            print("Campaigns:", campaigns)

            for i in range(min(12, len(df))):

                row = [
                    str(v).strip()
                    for v in df.iloc[i].tolist()
                    if pd.notna(v)
                ]

                if row:
                    print(i, "|", " | ".join(row))

            inventory.append({
                "file": path.name,
                "engine": engine,
                "sheet": sheet,
                "table_number": number,
                "rows": df.shape[0],
                "columns": df.shape[1],
                "campaigns": ";".join(campaigns)
            })

    except Exception as e:

        print("ERROR:", str(e))

        errors.append({
            "file": path.name,
            "error": str(e)
        })

inventory_df = pd.DataFrame(inventory)

inventory_df.to_csv(
    "data/metadata/hcp_historical_inventory.csv",
    index=False,
    encoding="utf-8-sig"
)

pd.DataFrame(
    errors,
    columns=["file", "error"]
).to_csv(
    "data/quarantine/hcp_historical_errors.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n" + "=" * 70)
print("FINAL SUMMARY")
print("=" * 70)

print("Workbooks found:", len(files))
print("Relevant tables:", len(inventory))
print("Errors:", len(errors))

if not inventory_df.empty:

    detailed = inventory_df[
        inventory_df["table_number"].isin([4, 5, 7, 8])
    ]

    print("\nDETAILED CROP CAMPAIGNS:")

    print(
        detailed[
            ["file", "sheet", "campaigns"]
        ].to_string(index=False)
    )

print("\nHISTORICAL AUDIT COMPLETED")
