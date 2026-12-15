import io
import json
import shutil
import tempfile
import requests

from pathlib import Path
from morning_paper.art_rights import publication_eligible
from datetime import datetime, timezone
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
COLLECTION = ROOT / "assets/covers/acquisitions"


def acquire_artwork(provider, raw, metadata):

    if not publication_eligible(metadata):
        raise ValueError("Artwork rights not approved")

    image_url = metadata.get("primaryImage")

    if not image_url:
        raise ValueError("No downloadable image")

    art_id = f"{provider}_{metadata['objectID']}"

    COLLECTION.mkdir(parents=True, exist_ok=True)

    folder = COLLECTION / art_id

    if folder.exists():
        print(f"Already acquired: {art_id}")
        return folder

    response = requests.get(image_url, timeout=60)
    response.raise_for_status()

    image_bytes = response.content

    with Image.open(io.BytesIO(image_bytes)) as image:
        image_format = image.format
        image.verify()

    if image_format != "JPEG":
        raise ValueError(
            f"Unexpected image format: {image_format}"
        )

    metadata = dict(metadata)

    metadata.update({
        "acquisition_date": datetime.now(
            timezone.utc
        ).isoformat(),
        "personal_rating": "love",
        "collection": "unclassified"
    })

    temporary = Path(tempfile.mkdtemp(
        prefix=".acquiring-",
        dir=COLLECTION
    ))

    try:
        (temporary / "original.jpg").write_bytes(
            image_bytes
        )

        (temporary / "source_metadata.json").write_text(
            json.dumps(raw, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        (temporary / "metadata.json").write_text(
            json.dumps(
                metadata,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        temporary.rename(folder)

    finally:
        if temporary.exists():
            shutil.rmtree(temporary)

    print(f"Acquired: {metadata['title']}")

    return folder
