from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

with open(ROOT / "models/feature_schema.json") as f:
    schema = json.load(f)

row = {feature: 0.0 for feature in schema["features"]}

row.update({
    "campaign": "2020-2021",
    "year": 2021,
    "region": "Beni Mellal-Khenifra",
    "geo_level": "province",
    "location_key": "azilal",
    "crop": "soft_wheat",
    "area_ha": 10,
    "production_t": 20,
    "yield_t_ha": 2.0,
    "source": "synthetic_ci_only",
    "climate_days": 365,
    "rainfall_mm": 400,
    "temperature_mean": 18,
    "temperature_max": 30,
    "temperature_min": 8,
    "humidity_mean": 60,
    "wind_mean": 2,
    "solar_mean": 5,
    "latitude": 32,
    "longitude": -6
})

output = ROOT / "tests/fixtures/synthetic_dataset.csv"

pd.DataFrame([row]).to_csv(output, index=False)

print("Synthetic CI dataset created:", output)
