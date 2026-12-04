from pathlib import Path
import pandas as pd
import zipfile

archive = Path("data/raw/faostat/faostat_production.zip")
output = Path("data/raw/faostat/morocco_agriculture.csv")

if not zipfile.is_zipfile(archive):
    raise ValueError("Invalid ZIP file")

with zipfile.ZipFile(archive) as z:
    files = z.namelist()

    print("Archive contents:", files)

    candidates = [
        f for f in files
        if f.endswith(".csv")
        and "Normalized" in f
    ]

    if not candidates:
        raise ValueError("Main CSV not found")

    csv_file = max(candidates, key=lambda f: z.getinfo(f).file_size)

    print("Reading:", csv_file)

    first = True
    total = 0

    with z.open(csv_file) as source:
        for chunk in pd.read_csv(
            source,
            encoding="latin-1",
            chunksize=100000,
            low_memory=False
        ):
            morocco = chunk[chunk["Area"] == "Morocco"]

            if not morocco.empty:
                morocco.to_csv(
                    output,
                    mode="w" if first else "a",
                    header=first,
                    index=False,
                    encoding="utf-8"
                )

                first = False
                total += len(morocco)

    if first:
        raise ValueError("No Morocco records found")

print("Morocco rows extracted:", total)

df = pd.read_csv(output)

print("\nDIMENSIONS:", df.shape)
print("\nCOLUMNS:", df.columns.tolist())
print("\nYEARS:", df["Year"].min(), "-", df["Year"].max())
print("\nITEMS:", df["Item"].nunique())
print("\nELEMENTS:")
print(df["Element"].value_counts().to_string())
print("\nUNITS:")
print(df["Unit"].value_counts().to_string())
print("\nSAMPLE:")
print(df.head().to_string(index=False))

print("\nFAOSTAT EXTRACTION COMPLETED")
