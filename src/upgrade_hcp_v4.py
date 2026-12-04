from pathlib import Path

path = Path("src/extract_hcp.py")
code = path.read_text(encoding="utf-8-sig")

helpers = '''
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
        value = value.replace("\\u00a0", "")
        value = value.replace("\\u202f", "")
        value = value.replace(",", ".")

    return pd.to_numeric(value, errors="coerce")

'''

replacements = [
    (
        "records = []",
        helpers + "\nrecords = []"
    ),
    (
        '"location_key": normalize(location),',
        '"location_key": normalize_province(location),'
    ),
    (
        '''value = pd.to_numeric(
                    raw, errors="coerce"
                )''',
        '''value = parse_numeric(raw)'''
    )
]

for old, new in replacements:

    if old not in code:
        raise RuntimeError(
            "Expected code not found: " + old
        )

    code = code.replace(old, new, 1)

compile(code, str(path), "exec")

path.write_text(code, encoding="utf-8")

print("HCP EXTRACTOR V4 UPDATED")
