from pathlib import Path
import zipfile
import shutil

root = Path("data/raw/hcp_archives")
output = Path("data/raw/hcp")

for archive in root.glob("*.zip"):

    print("\nARCHIVE:", archive.name)

    with zipfile.ZipFile(archive) as z:

        for member in z.namelist():

            name = Path(member).name

            if (
                "agriculture" in name.lower()
                and name.lower().endswith(".xlsx")
            ):

                folder = output / archive.stem
                folder.mkdir(parents=True, exist_ok=True)

                target = folder / name

                with z.open(member) as source:
                    with open(target, "wb") as dest:
                        shutil.copyfileobj(source, dest)

                print("EXTRACTED:", target)

print("\nEXTRACTION COMPLETED")
