from pathlib import Path
import requests
import pandas as pd
import json
import re
import unicodedata
from shapely.geometry import shape

folder = Path("data/raw/geography")
folder.mkdir(parents=True, exist_ok=True)

url = "https://www.geoboundaries.org/api/current/gbOpen/MAR/ADM2/"

response = requests.get(url, timeout=120)
response.raise_for_status()
metadata = response.json()

(folder / "metadata.json").write_text(
    json.dumps(metadata, indent=2),
    encoding="utf-8"
)

response = requests.get(
    metadata["gjDownloadURL"],
    timeout=180
)
response.raise_for_status()

geojson = response.json()

(folder / "morocco_provinces.geojson").write_text(
    json.dumps(geojson, ensure_ascii=False),
    encoding="utf-8"
)

def normalize(value):
    value = unicodedata.normalize("NFKD", str(value))
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]", "", value.lower())

records = []

for feature in geojson["features"]:

    name = feature["properties"]["shapeName"]
    geometry = shape(feature["geometry"])
    point = geometry.representative_point()

    records.append({
        "province": name,
        "location_key": normalize(name),
        "latitude": point.y,
        "longitude": point.x
    })

geo = pd.DataFrame(records)

geo.to_csv(
    "data/metadata/morocco_province_coordinates.csv",
    index=False
)

agri = pd.read_csv(
    "data/processed/hcp_provincial_extended.csv"
)

locations = agri[
    ["region", "location_key"]
].drop_duplicates()

matched = locations.merge(
    geo,
    on="location_key",
    how="left"
)

matched.to_csv(
    "data/metadata/hcp_province_coordinates.csv",
    index=False
)

missing = matched[matched.latitude.isna()]

print("GEOGRAPHICAL PROVINCES:", len(geo))
print("HCP LOCATIONS:", len(locations))
print("MATCHED:", matched.latitude.notna().sum())
print("UNMATCHED:", len(missing))

print("\nUNMATCHED LOCATIONS:")
print(missing.to_string(index=False))

print("\nGEOGRAPHICAL SOURCE NAMES:")
print(geo[["province","location_key"]].to_string(index=False))

print("\nGEOGRAPHICAL COLLECTION COMPLETED")
