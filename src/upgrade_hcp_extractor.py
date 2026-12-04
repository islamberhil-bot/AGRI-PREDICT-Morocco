from pathlib import Path

path = Path("src/extract_hcp.py")
code = path.read_text(encoding="utf-8-sig")

replacements = [
    (
        'files = sorted(f for f in ROOT.rglob("*.xlsx") if "agriculture" in f.name.lower())',
        '''files = sorted(
    f for f in ROOT.rglob("*")
    if f.is_file()
    and "agriculture" in f.name.lower()
    and f.suffix.lower() in [".xls", ".xlsx"]
)'''
    ),
    (
        'excel = pd.ExcelFile(path, engine="openpyxl")',
        '''engine = "xlrd" if path.suffix.lower() == ".xls" else "openpyxl"
    excel = pd.ExcelFile(path, engine=engine)'''
    ),
    (
        r'r"AG,\s*(\d+)"',
        r'r"(?:AG\s*[,.\-_ ]\s*)?(\d+)"'
    ),
    (
        '''        region = None
        count = 0''',
        '''        unit_text = normalize(df.iloc[header_row, 0])

        expected_unit = (
            "milliersdhectares"
            if indicator == "area_ha"
            else "milliersdequintaux"
        )

        if expected_unit not in unit_text:
            issues.append({
                "file": path.name,
                "sheet": sheet,
                "reason": "Unverified unit: " + str(df.iloc[header_row, 0])
            })
            continue

        region = None
        count = 0'''
    ),
    (
        '''                if pd.isna(value):
                    continue''',
        '''                if pd.isna(value):
                    if pd.notna(raw):
                        issues.append({
                            "file": path.name,
                            "sheet": sheet,
                            "row": i + 1,
                            "column": col + 1,
                            "campaign": campaign,
                            "location": location,
                            "crop": crop,
                            "raw_value": str(raw),
                            "reason": "Non-numeric observation"
                        })
                    continue'''
    )
]

for old, new in replacements:
    if old not in code:
        raise RuntimeError(
            "Expected code not found: " + old[:100]
        )

    code = code.replace(old, new, 1)

compile(code, str(path), "exec")

path.write_text(code, encoding="utf-8")

print("HCP EXTRACTOR V3 UPDATED SUCCESSFULLY")
