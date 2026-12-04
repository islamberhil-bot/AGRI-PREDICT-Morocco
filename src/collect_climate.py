from pathlib import Path
import pandas as pd
import requests
import json
import time

ROOT = Path("data/raw/climate/nasa_power")
ROOT.mkdir(parents=True, exist_ok=True)

coordinates = pd.read_csv(
    "data/metadata/hcp_province_coordinates.csv"
)

parameters = [
    "T2M",
    "T2M_MAX",
    "T2M_MIN",
    "PRECTOTCORR",
    "RH2M",
    "WS2M",
    "ALLSKY_SFC_SW_DWN"
]

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

frames = []
errors = []

session = requests.Session()

total = len(coordinates)

for index, row in enumerate(
    coordinates.itertuples(index=False), 1
):

    key = row.location_key

    target = ROOT / f"{key}.json"

    print(f"\n[{index}/{total}] {key}", flush=True)

    try:

        if target.exists():

            data = json.loads(
                target.read_text(encoding="utf-8")
            )

            print("Already downloaded")

        else:

            params = {
                "parameters": ",".join(parameters),
                "community": "AG",
                "longitude": round(row.longitude, 4),
                "latitude": round(row.latitude, 4),
                "start": "20120101",
                "end": "20241231",
                "format": "JSON"
            }

            for attempt in range(3):

                try:

                    response = session.get(
                        URL,
                        params=params,
                        timeout=180
                    )

                    response.raise_for_status()

                    data = response.json()

                    if "properties" not in data:
                        raise ValueError("Invalid API response")

                    break

                except Exception:

                    if attempt == 2:
                        raise

                    time.sleep(5 * (attempt + 1))

            target.write_text(
                json.dumps(data),
                encoding="utf-8"
            )

            time.sleep(1)

        values = data["properties"]["parameter"]

        df = pd.DataFrame(values)

        df.index.name = "date"

        df = df.reset_index()

        df["date"] = pd.to_datetime(
            df["date"], format="%Y%m%d"
        )

        df["location_key"] = key
        df["region"] = row.region
        df["latitude"] = row.latitude
        df["longitude"] = row.longitude

        fill_value = data.get(
            "header", {}
        ).get("fill_value", -999)

        df[parameters] = df[parameters].replace(
            fill_value, float("nan")
        )

        frames.append(df)

        print("SUCCESS:", len(df), "daily records")

    except Exception as e:

        print("ERROR:", str(e))

        errors.append({
            "location_key": key,
            "error": str(e)
        })

pd.DataFrame(
    errors,
    columns=["location_key", "error"]
).to_csv(
    "data/quarantine/nasa_power_errors.csv",
    index=False
)

if not frames:
    raise RuntimeError("No climate data collected")

climate = pd.concat(frames, ignore_index=True)

climate = climate.sort_values(
    ["location_key", "date"]
)

climate.to_csv(
    "data/processed/climate_daily.csv",
    index=False
)

print("\n" + "=" * 60)
print("CLIMATE COLLECTION SUMMARY")
print("=" * 60)

print("Total records:", len(climate))
print("Provinces:", climate.location_key.nunique())
print("Start:", climate.date.min())
print("End:", climate.date.max())
print("Failed locations:", len(errors))

print("\nMISSING VALUES:")
print(climate.isna().sum().to_string())

print("\nCLIMATE COLLECTION COMPLETED")
