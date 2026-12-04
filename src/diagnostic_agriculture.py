from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

path = Path("data/raw/agriculture/production_vegetale_2010_2022.xlsx")

wb = load_workbook(path)
ws = wb.active

print("=" * 70)
print("AGRI-PREDICT - STRUCTURAL DIAGNOSTIC")
print("=" * 70)

print("\n1. EXCEL STRUCTURE")
print("Sheets:", wb.sheetnames)
print("Max rows:", ws.max_row)
print("Max columns:", ws.max_column)
print("Hidden columns:", [
    k for k, v in ws.column_dimensions.items() if v.hidden
])
print("Merged cells:", list(ws.merged_cells.ranges))
print("Defined names:", list(wb.defined_names))

comments = [
    (cell.coordinate, cell.comment.text)
    for row in ws.iter_rows()
    for cell in row
    if cell.comment
]

print("Comments:", comments[:10])

df = pd.read_excel(path)
df.columns = ["campaign", "sector", "crop", "indicator", "value"]

print("\n2. DUPLICATES BY CAMPAIGN")

keys = ["campaign", "sector", "crop", "indicator"]

for campaign, group in df.groupby("campaign"):
    print(
        campaign,
        "| Rows:", len(group),
        "| Exact duplicates:", group.duplicated().sum(),
        "| Repeated keys:",
        group.duplicated(subset=keys, keep=False).sum()
    )

print("\n3. WHEAT OBSERVATIONS")

wheat = df[df["crop"].str.contains("tendre", case=False, na=False)]

summary = wheat.groupby(
    ["campaign", "indicator"]
)["value"].agg(["count", "min", "max", "sum"])

print(summary.to_string())

print("\n4. ZERO VALUES")
print(df[df["value"] == 0].to_string(index=False))

print("\n5. EXCEL RAW TEXT REPRESENTATION")
for cell in ws[1]:
    print(ascii(cell.value))

for cell in ws[2]:
    print(ascii(cell.value))

print("\nDIAGNOSTIC COMPLETED")
