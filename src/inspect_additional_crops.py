from pathlib import Path
import pandas as pd
import re
import unicodedata
import warnings
import sys

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")

ROOT = Path("data/raw/hcp")

def normalize(value):
    text = unicodedata.normalize("NFKD", str(value))
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    ).lower()

files = sorted(
    f for f in ROOT.rglob("*")
    if f.is_file()
    and "agriculture" in f.name.lower()
    and f.suffix.lower() in [".xls", ".xlsx"]
)

inventory = []

for path in files:

    print("\n" + "=" * 70)
    print("FILE:", path.name)

    engine = (
        "xlrd" if path.suffix.lower() == ".xls"
        else "openpyxl"
    )

    with pd.ExcelFile(path, engine=engine) as excel:

        for sheet in excel.sheet_names:

            match = re.fullmatch(
                r"(?:AG\s*[,.\-_ ]\s*)?(\d+)",
                sheet.strip(),
                re.I
            )

            if not match or int(match.group(1)) not in [9, 10]:
                continue

            df = pd.read_excel(
                excel,
                sheet_name=sheet,
                header=None
            )

            df = df.dropna(axis=1, how="all")

            print("\nSHEET:", sheet)
            print("DIMENSIONS:", df.shape)

            print(df.head(15).to_string(
                index=True,
                header=False
            ))

            crops = []

            keywords = {
                "betterave": "sugar_beet",
                "canne": "sugar_cane",
                "arachide": "peanut",
                "sesame": "sesame",
                "tournesol": "sunflower",
                "colza": "rapeseed"
            }

            print("\nCROP HEADERS AND SECTIONS:")

            for i, row in df.iterrows():

                for col, value in row.items():

                    if pd.isna(value):
                        continue

                    text = normalize(value)

                    for word, crop in keywords.items():

                        if word in text:

                            if crop not in crops:
                                crops.append(crop)

                            print(
                                "Row:", i + 1,
                                "| Column:", col + 1,
                                "| Crop:", crop,
                                "| Original:", value
                            )

            text = " ".join(
                str(v)
                for v in df.head(15).to_numpy().ravel()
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

            inventory.append({
                "file": path.name,
                "sheet": sheet,
                "campaigns": ";".join(sorted(campaigns)),
                "crops": ";".join(crops),
                "rows": df.shape[0],
                "columns": df.shape[1]
            })

result = pd.DataFrame(inventory)

result.to_csv(
    "data/metadata/hcp_additional_crops_inventory.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n" + "=" * 70)
print("FINAL SUMMARY")
print("=" * 70)

print(result.to_string(index=False))

print("\nADDITIONAL CROPS INSPECTION COMPLETED")
