from morning_paper.art_rights import publication_eligible

import requests
import json
import time
from pathlib import Path
from datetime import datetime
from PIL import Image
from io import BytesIO

BASE_URL = (
    "https://collectionapi.metmuseum.org"
    "/public/collection/v1/objects"
)

DEST = Path("assets/covers/acquisitions")
DEST.mkdir(parents=True, exist_ok=True)

OBJECT_IDS = [
    56995,
    57342,
    460057,
    392241,
    392242
]

for object_id in OBJECT_IDS:
    try:
        response = requests.get(
            f"{BASE_URL}/{object_id}",
            timeout=30
        )
        response.raise_for_status()
        art = response.json()

        if not publication_eligible(art):
            print(f"Skipped {object_id}: rights restriction")
            continue

        image_url = art.get("primaryImage")

        if not image_url:
            print(f"Skipped {object_id}: no image")
            continue

        response = requests.get(image_url, timeout=60)
        response.raise_for_status()

        image = Image.open(BytesIO(response.content))
        image.verify()

        folder = DEST / f"met_{object_id}"
        folder.mkdir(exist_ok=True)

        extension = {
            "JPEG": "jpg",
            "PNG": "png",
            "TIFF": "tiff",
            "WEBP": "webp"
        }.get(image.format)

        if not extension:
            print(f"Skipped {object_id}: unsupported format")
            continue

        image_path = folder / f"original.{extension}"
        image_path.write_bytes(response.content)

        art["acquisition_date"] = datetime.now().isoformat()
        art["personal_rating"] = "love"
        art["collection"] = "unclassified"
        art["institution"] = "Metropolitan Museum of Art"

        (folder / "metadata.json").write_text(
            json.dumps(art, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        print(f"Acquired: {art['title']}")
        print(f"  Saved to: {folder}")

    except Exception as error:
        print(f"Failed {object_id}: {error}")

    finally:
        time.sleep(1)
