from pathlib import Path
import pandas as pd
import hashlib
import zipfile

path = Path("data/raw/agriculture/production_vegetale_2010_2022.xlsx")

print("=" * 70)
print("AGRI-PREDICT MOROCCO - DATASET INSPECTION")
print("=" * 70)

print("\n1. FILE INFORMATION")
print("File:", path.name)
print("Size:", path.stat().st_size, "bytes")
print("SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
print("Valid XLSX container:", zipfile.is_zipfile(path))

excel = pd.ExcelFile(path, engine="openpyxl")

print("\n2. EXCEL SHEETS")
print("Number of sheets:", len(excel.sheet_names))
print("Sheets:", excel.sheet_names)

for sheet in excel.sheet_names:
    df = pd.read_excel(excel, sheet_name=sheet, header=None)

    print("\n" + "=" * 70)
    print("SHEET:", sheet)
    print("=" * 70)

    print("Rows:", df.shape[0])
    print("Columns:", df.shape[1])

    print("\nFIRST 15 ROWS:")
    print(df.head(15).to_string(index=False, header=False))

    print("\nEMPTY CELLS:", df.isna().sum().sum())

print("\nINSPECTION COMPLETED")
