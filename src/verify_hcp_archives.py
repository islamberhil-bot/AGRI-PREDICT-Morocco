from pathlib import Path
import zipfile

for p in sorted(Path("data/raw/hcp_archives").glob("HCP_*.zip")):

    with p.open("rb") as f:
        signature = f.read(8)

    if zipfile.is_zipfile(p):
        fmt = "ZIP"
    elif signature.startswith(b"Rar!"):
        fmt = "RAR"
    elif signature.startswith(b"7z"):
        fmt = "7ZIP"
    else:
        fmt = "UNKNOWN"

    print(p.name, "|", p.stat().st_size, "bytes", "|", fmt)
