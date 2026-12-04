from pathlib import Path
import pandas as pd
import unicodedata
import warnings
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

warnings.filterwarnings(
    "ignore",
    message="Unknown extension is not supported"
)

ROOT = Path("data/raw/hcp")
OUTPUT = Path("data/processed")
QUARANTINE = Path("data/quarantine")

OUTPUT.mkdir(parents=True, exist_ok=True)
QUARANTINE.mkdir(parents=True, exist_ok=True)

def normalize(value):
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]", "", text.lower())

regions = [
    "Tanger-Tetouan-Al Hoceima",
    "L'Oriental",
    "Fes-Meknes",
    "Rabat-Sale-Kenitra",
    "Beni Mellal-Khenifra",
    "Casablanca-Settat",
    "Marrakech-Safi",
    "Draa-Tafilalet",
    "Souss-Massa",
    "Guelmim-Oued Noun",
    "Laayoune-Sakia El Hamra",
    "Dakhla-Oued Ed-Dahab"
]

region_map = {
    normalize(region): region
    for region in regions
}

tables = {
    4: ("area_ha", 1000),
    5: ("production_t", 100),
    7: ("area_ha", 1000),
    8: ("production_t", 100)
}

crop_map = {
    "bledur": "durum_wheat",
    "bletendre": "soft_wheat",
    "orge": "barley",
    "mais": "maize",
    "feves": "fava_beans",
    "petitspois": "peas",
    "poischiches": "chickpeas",
    "lentilles": "lentils"
}


province_aliases = {
    "berchid": "berrechid",
    "mediona": "mediouna",
    "taroudannt": "taroudant",
    "taroudante": "taroudant",
    "mdiaqfnideq": "mdiqfnideq"
}

region_map["oriental"] = "L'Oriental"

def normalize_province(value):
    key = normalize(value)
    return province_aliases.get(key, key)

def parse_numeric(value):
    if pd.isna(value):
        return float("nan")

    if isinstance(value, str):
        value = value.strip()
        value = value.replace(" ", "")
        value = value.replace("\u00a0", "")
        value = value.replace("\u202f", "")
        value = value.replace(",", ".")

    return pd.to_numeric(value, errors="coerce")


records = []
issues = []

files = sorted(
    f for f in ROOT.rglob("*")
    if f.is_file()
    and "agriculture" in f.name.lower()
    and f.suffix.lower() in [".xls", ".xlsx"]
)

print("Agriculture workbooks:", len(files))

for path in files:

    print("\nFILE:", path.name)

    engine = "xlrd" if path.suffix.lower() == ".xls" else "openpyxl"
    excel = pd.ExcelFile(path, engine=engine)

    for sheet in excel.sheet_names:

        match = re.fullmatch(
            r"(?:AG\s*[,.\-_ ]\s*)?(\d+)", sheet.strip(), re.I
        )

        if not match:
            continue

        number = int(match.group(1))

        if number not in tables:
            continue

        indicator, multiplier = tables[number]

        df = pd.read_excel(
            excel, sheet_name=sheet, header=None
        )

        campaign = None
        header_row = None
        columns = {}

        for i in range(min(15, len(df))):

            label = str(df.iloc[i, 0])

            years = re.search(
                r"(20\d{2})\s*[-/]\s*(20\d{2})",
                label
            )

            if years:
                start, end = sorted(
                    map(int, years.groups())
                )
                if end == start + 1:
                    campaign = f"{start}/{end}"

            candidates = {}

            for j in range(1, df.shape[1]):
                key = normalize(df.iloc[i, j])

                if key in crop_map:
                    candidates[j] = crop_map[key]

            if len(candidates) == 4:
                header_row = i
                columns = candidates

        if campaign is None or header_row is None:
            issues.append({
                "file": path.name,
                "sheet": sheet,
                "reason": "Unrecognized header or campaign"
            })
            continue

        unit_text = normalize(df.iloc[header_row, 0])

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
        count = 0

        for i in range(header_row + 1, len(df)):

            label = df.iloc[i, 0]

            if pd.isna(label):
                continue

            label = str(label).strip()
            key = normalize(label)

            if key.startswith("source"):
                break

            if key in ["total", "ensemble", "maroc"]:
                break

            if key in region_map:
                region = region_map[key]
                level = "region"
                location = region

            elif region is not None:
                level = "province"
                location = label

            else:
                continue

            for col, crop in columns.items():

                raw = df.iloc[i, col]

                value = parse_numeric(raw)

                if pd.isna(value):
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
                    continue

                records.append({
                    "campaign": campaign,
                    "year": int(campaign[-4:]),
                    "region": region,
                    "geo_level": level,
                    "location": location,
                    "location_key": normalize_province(location),
                    "crop": crop,
                    "indicator": indicator,
                    "value": float(value) * multiplier,
                    "source_file": path.name,
                    "source_sheet": sheet,
                    "source_row": i + 1
                })

                count += 1

        print(
            sheet, "|", campaign,
            "| Extracted:", count
        )

if not records:
    raise RuntimeError("No agricultural records extracted")

long = pd.DataFrame(records)

long.to_csv(
    OUTPUT / "hcp_agriculture_long.csv",
    index=False,
    encoding="utf-8-sig"
)

keys = [
    "campaign", "year", "region",
    "geo_level", "location_key", "crop"
]

duplicate_mask = long.duplicated(
    keys + ["indicator"], keep=False
)

duplicates = long[duplicate_mask]

duplicates.to_csv(
    QUARANTINE / "hcp_duplicate_keys.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nDuplicate indicator rows:", len(duplicates))

clean = long[~duplicate_mask].copy()

wide = clean.pivot(
    index=keys,
    columns="indicator",
    values="value"
).reset_index()

wide.columns.name = None

valid = (
    wide["area_ha"].gt(0)
    & wide["production_t"].ge(0)
)

wide[~valid].to_csv(
    QUARANTINE / "hcp_incomplete.csv",
    index=False,
    encoding="utf-8-sig"
)

wide = wide[valid].copy()

wide["yield_t_ha"] = (
    wide["production_t"] / wide["area_ha"]
)

wide["source"] = "HCP"

regional = wide[wide["geo_level"] == "region"]
provincial = wide[wide["geo_level"] == "province"]

regional.to_csv(
    OUTPUT / "hcp_crops_regional.csv",
    index=False,
    encoding="utf-8-sig"
)

provincial.to_csv(
    OUTPUT / "hcp_crops_provincial.csv",
    index=False,
    encoding="utf-8-sig"
)

pd.DataFrame(issues).to_csv(
    QUARANTINE / "hcp_extraction_issues.csv",
    index=False
)

print("\n" + "=" * 60)
print("EXTRACTION SUMMARY")
print("=" * 60)

print("Raw indicator records:", len(long))
print("Valid regional records:", len(regional))
print("Valid provincial records:", len(provincial))
print("Campaigns:", wide["campaign"].unique())
print("Regions:", regional["region"].nunique())
print("Provinces:", provincial["location_key"].nunique())
print("Issues:", len(issues))

print("\nRECORDS PER CROP:")
print(wide["crop"].value_counts().to_string())

print("\nYIELD STATISTICS:")
print(
    provincial.groupby("crop")["yield_t_ha"]
    .agg(["count", "min", "median", "max"])
    .to_string()
)

print("\nSAMPLE:")
print(provincial.head(15).to_string(index=False))

print("\nEXTRACTION COMPLETED")

