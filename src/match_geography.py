import pandas as pd
import unicodedata
import re

def normalize(name):

    name = str(name)

    name = re.sub(
        r"[\u0600-\u06FF]+", "", name
    )

    name = unicodedata.normalize("NFKD", name)

    name = "".join(
        c for c in name
        if not unicodedata.combining(c)
    ).lower()

    name = re.sub(
        r"\b(province|prefecture|de|du|des|of)\b",
        "", name
    )

    name = re.sub(r"\bd['’]", "", name)
    name = re.sub(r"[^a-z0-9]", "", name)

    aliases = {
        "tangierassilah": "tangerassilah",
        "tangierasilah": "tangerassilah",
        "taroudannt": "taroudant",
        "taroudante": "taroudant",
        "berchid": "berrechid",
        "mediona": "mediouna",
        "mdiaqfnideq": "mdiqfnideq",
        "tetuan": "tetouan",
        "fez": "fes",
        "marrakesh": "marrakech",
        "mohammedia": "mohammadia",
        "skhirattemara": "skhiratetemara",
        "chtoukaaitbaha": "chtoukaaitbaha",
        "inezganeaitmelloul": "inezganeaitmelloul",
        "kelaadessraghna": "elkelaadessraghna"
    }

    return aliases.get(name, name)

geo = pd.read_csv(
    "data/metadata/morocco_province_coordinates.csv"
)

geo["location_key"] = geo["province"].apply(normalize)

duplicates = geo[
    geo.duplicated("location_key", keep=False)
]

geo = geo[
    ~geo.duplicated("location_key", keep=False)
]

agri = pd.read_csv(
    "data/processed/hcp_provincial_extended.csv"
)

locations = agri[
    ["region", "location_key"]
].drop_duplicates()

matched = locations.merge(
    geo,
    on="location_key",
    how="left",
    validate="many_to_one"
)

matched.to_csv(
    "data/metadata/hcp_province_coordinates.csv",
    index=False
)

missing = matched[matched.latitude.isna()]

missing.to_csv(
    "data/quarantine/hcp_missing_coordinates.csv",
    index=False
)

print("TOTAL LOCATIONS:", len(locations))
print("MATCHED:", matched.latitude.notna().sum())
print("UNMATCHED:", len(missing))
print("AMBIGUOUS GEO RECORDS:", len(duplicates))

print("\nUNMATCHED:")
print(missing.to_string(index=False))

print("\nGEOGRAPHICAL KEYS:")
print(geo[["province", "location_key"]].to_string(index=False))

print("\nNORMALIZATION COMPLETED")
