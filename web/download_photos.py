import requests
import re
import html
from pathlib import Path

folder = Path("static/images")
folder.mkdir(parents=True, exist_ok=True)

photos = {
    "morocco-fields.jpg": "https://unsplash.com/photos/NzLw3on7UYs",
    "cereals.jpg": "https://unsplash.com/photos/4RP0GbbcJ4Y",
    "legumes.jpg": "https://images.pexels.com/photos/2255935/pexels-photo-2255935.jpeg",
    "oilseeds.jpg": "https://unsplash.com/photos/mj1hCRLal_s"
}

for name, url in photos.items():
    try:
        if "unsplash.com/photos/" in url:
            response = requests.get(url, headers={
                "User-Agent": "Mozilla/5.0"
            }, timeout=30)
            response.raise_for_status()

            match = re.search(
                r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
                response.text
            )

            if not match:
                raise ValueError("Image URL not found")

            url = html.unescape(match.group(1))

        response = requests.get(url, timeout=40)
        response.raise_for_status()

        if not response.headers.get("Content-Type", "").startswith("image/"):
            raise ValueError("Invalid image")

        (folder / name).write_bytes(response.content)
        print(name, "OK")

    except Exception as error:
        print(name, error)
