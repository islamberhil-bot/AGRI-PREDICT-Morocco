from pathlib import Path
import pandas as pd
import unicodedata
import re
import warnings

warnings.filterwarnings("ignore")

ROOT = Path("data/raw/hcp")

def norm(value):
    text = unicodedata.normalize("NFKD", str(value))
    return re.sub(r"[^a-z0-9]", "", text.lower())

regions = {
    norm(x): x for x in [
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
}

def norm(value):
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(c for c in text
                   if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", text.lower())

regions = {norm(v): v for v in regions.values()}
regions["oriental"] = "L'Oriental"

aliases = {
    "berchid": "berrechid",
    "mediona": "mediouna",
    "taroudannt": "taroudant",
    "taroudante": "taroudant",
    "mdiaqfnideq": "mdiqfnideq"
}

crops = {
    "betteraveasucre": "sugar_beet",
    "canneasucre": "sugar_cane",
    "arachide": "peanut",
    "sesame": "sesame",
    "tournesol": "sunflower",
    "colza": "rapeseed"
}

editions = {
    "Agriculture 2015 fin.xls": 2016,
    "3-Agriculture 2017.xlsx": 2017,
    "Agriculture.xlsx": 2018,
    "2.1 Agriculture 2019.xlsx": 2019,
    "3.AGRICULTURE A.S2020.xlsx": 2020,
    "3.1 Agriculture 2021.xlsx": 2021,
    "3. Agriculture_AS 2022.xlsx": 2022,
    "3. Agriculture_AS 2023.xlsx": 2023,
    "3. Agriculture_AS 2024.xlsx": 2024,
    "3. Agriculture_AS 20252.xlsx": 2025
}

catalog = pd.read_csv(
    "data/metadata/hcp_province_catalog.csv"
)

known = set(zip(
    catalog["region"],
    catalog["location_key"]
))

def numeric(x):
    if isinstance(x, str):
        x = re.sub(r"\s+", "", x).replace(",", ".")
    return pd.to_numeric(x, errors="coerce")

def campaign(x):
    m = re.search(r"(20\d{2})\s*[-/]\s*(20\d{2})", str(x))
    if m:
        a, b = sorted(map(int, m.groups()))
        if b == a + 1:
            return a, b
    return None

records = []
issues = []

for path in ROOT.rglob("*"):
    if path.name not in editions:
        continue

    engine = "xlrd" if path.suffix == ".xls" else "openpyxl"

    with pd.ExcelFile(path, engine=engine) as excel:

        for sheet in excel.sheet_names:

            m = re.fullmatch(
                r"(?:AG\s*[,.\-_ ]\s*)?(9|10)",
                sheet.strip(), re.I
            )

            if not m:
                continue

            df = pd.read_excel(
                excel, sheet_name=sheet, header=None
            ).iloc[:, :10]

            headers = df.head(12)

            unit_text = norm(" ".join(
                str(v) for v in headers.to_numpy().ravel()
                if pd.notna(v)
            ))

            units_ok = (
                ("milliersdhectares" in unit_text and
                 "milliersdequintaux" in unit_text)
                or
                ("superficieen103" in unit_text and
                 "productionen103" in unit_text and
                 "بألف هكتار" in str(headers.to_numpy()) and
                 "بألف قنطار" in str(headers.to_numpy()))
            )

            if not units_ok:
                issues.append([path.name, sheet, 0,
                               "Unverified units"])
                continue

            indicator_row = None
            pairs = []

            for i in range(min(12, len(df))):

                pairs = [
                    (j, j+1)
                    for j in range(1, df.shape[1]-1)
                    if norm(df.iat[i,j]) == "production"
                    and norm(df.iat[i,j+1]) == "superficie"
                ]

                if pairs:
                    indicator_row = i
                    break

            if indicator_row is None:
                issues.append([path.name, sheet, 0,
                               "Indicator header missing"])
                continue

            mapping = []
            global_campaign = None

            for i in range(indicator_row):
                c = campaign(df.iat[i,0])
                if c:
                    global_campaign = c

            for p, a in pairs:

                period = None
                crop = None

                for i in range(indicator_row):

                    for j in [p, a]:
                        c = campaign(df.iat[i,j])
                        if c:
                            period = c

                        key = norm(df.iat[i,j])
                        if key in crops:
                            crop = crops[key]

                period = period or global_campaign

                if period:
                    mapping.append((p, a, period, crop))

            region = None
            section_crop = None
            before = len(records)

            for i in range(indicator_row+1, len(df)):

                label = df.iat[i,0]

                if pd.isna(label):
                    continue

                key = norm(label)

                if key in crops:
                    section_crop = crops[key]
                    region = None
                    continue

                if key.startswith(("source","total","ensemble")):
                    region = None
                    continue

                if key in regions:
                    region = regions[key]
                    level = "region"
                    location = norm(region)
                elif region:
                    location = aliases.get(key, key)
                    level = "province"

                    if (region, location) not in known:
                        issues.append([
                            path.name, sheet, i+1,
                            "Unknown location: " + str(label)
                        ])
                        continue
                else:
                    continue

                for p, a, period, column_crop in mapping:

                    crop = column_crop or section_crop

                    if not crop:
                        continue

                    prod = numeric(df.iat[i,p])
                    area = numeric(df.iat[i,a])

                    if pd.isna(prod) or pd.isna(area):
                        continue

                    if area <= 0 or prod < 0:
                        continue

                    area *= 1000
                    prod *= 100

                    records.append({
                        "campaign": f"{period[0]}/{period[1]}",
                        "year": period[1],
                        "region": region,
                        "geo_level": level,
                        "location_key": location,
                        "crop": crop,
                        "area_ha": area,
                        "production_t": prod,
                        "yield_t_ha": prod / area,
                        "source": "HCP",
                        "edition": editions[path.name],
                        "source_file": path.name,
                        "sheet": sheet,
                        "row": i+1
                    })

            print(path.name, sheet,
                  "Extracted:", len(records)-before)

if not records:
    raise RuntimeError("No additional crops extracted")

extra = pd.DataFrame(records)

keys = [
    "year", "region", "geo_level",
    "location_key", "crop"
]

extra.to_csv(
    "data/processed/hcp_additional_crops_raw.csv",
    index=False
)

extra[extra.duplicated(keys, keep=False)].to_csv(
    "data/quarantine/hcp_additional_revisions.csv",
    index=False
)

extra = extra.sort_values("edition")

# Exclude ambiguous duplicate keys within the same edition.
extra = extra[
    ~extra.duplicated(keys + ["edition"], keep=False)
]

extra = extra.drop_duplicates(keys, keep="last")

pd.DataFrame(
    issues, columns=["file","sheet","row","reason"]
).to_csv(
    "data/quarantine/hcp_additional_issues.csv",
    index=False
)

extra.to_csv(
    "data/processed/hcp_additional_crops.csv",
    index=False
)

for level, filename in [
    ("province", "provincial"),
    ("region", "regional")
]:

    base = pd.read_csv(
        f"data/processed/hcp_crops_{filename}.csv"
    )

    added = extra[extra.geo_level == level]

    final = pd.concat(
        [base, added[base.columns]],
        ignore_index=True
    )

    assert not final.duplicated(keys).any()

    final.to_csv(
        f"data/processed/hcp_{filename}_extended.csv",
        index=False
    )

    print("\nLEVEL:", level)
    print("TOTAL:", len(final))
    print("CROPS:", final.crop.nunique())
    print(pd.crosstab(
        final.crop, final.year
    ).to_string())

print("\nADDITIONAL RECORDS:", len(extra))
print("ISSUES:", len(issues))
print("EXTRACTION COMPLETED")
