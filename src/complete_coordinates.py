import pandas as pd

path = "data/metadata/hcp_province_coordinates.csv"
df = pd.read_csv(path)

fallback = {
    "fquihbensalah": (32.50, -6.69),
    "elkelaadessraghna": (32.05, -7.41),
    "rehamna": (32.23, -7.95)
}

df["coordinate_source"] = "geoBoundaries"

for key, (lat, lon) in fallback.items():

    mask = (
        (df["location_key"] == key)
        & df["latitude"].isna()
    )

    df.loc[mask, "latitude"] = lat
    df.loc[mask, "longitude"] = lon
    df.loc[mask, "province"] = key
    df.loc[mask, "coordinate_source"] = "approximate_city"

df.to_csv(path, index=False)

print("TOTAL:", len(df))
print("MATCHED:", df.latitude.notna().sum())
print("MISSING:", df.latitude.isna().sum())
