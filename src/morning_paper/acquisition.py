import io
import json
import shutil
import tempfile
import requests

from pathlib import Path
import re

from morning_paper.art_rights import (
    publication_eligible,
    normalize_rights,
)

from morning_paper.art_review import (
    get_review,
    acquisition_eligible,
)
from datetime import datetime, timezone
from PIL import Image

from .storage import storage_root

ROOT = storage_root()
COLLECTION = ROOT / "assets/covers/acquisitions"


def acquire_artwork(
    provider,
    raw,
    metadata,
    *,
    acquisition_method="manual",
):
    if acquisition_method not in (
        "manual",
        "automatic_discovery",
    ):
        raise ValueError("Invalid acquisition method")


    art_id = f"{provider}_{metadata['objectID']}"

    if not re.fullmatch(r"[A-Za-z0-9_-]+", art_id):
        raise ValueError("Invalid artwork identifier")

    if metadata.get("provider", provider) != provider:
        raise ValueError("Artwork provider mismatch")

    review = get_review(art_id)
    rights = normalize_rights(metadata)

    if review is not None:
        if not acquisition_eligible(review):
            raise ValueError(
                "Artwork collection or rights review not approved"
            )

        reviewed_metadata = review["metadata"]

        if (
            reviewed_metadata.get("provider") != provider
            or reviewed_metadata.get("objectID")
            != metadata.get("objectID")
        ):
            raise ValueError("Reviewed artwork identity mismatch")

        reviewed_rights = normalize_rights(reviewed_metadata)

        for field in ("status", "statement", "source"):
            if rights[field] != reviewed_rights[field]:
                raise ValueError(
                    "Artwork rights changed; further review required"
                )

        if metadata.get("primaryImage") != reviewed_metadata.get("primaryImage"):
            raise ValueError(
                "Artwork image changed; further review required"
            )

        metadata = dict(metadata)
        metadata["rights"] = reviewed_rights

    elif rights["status"] == "no_known_restrictions":
        raise ValueError("Persistent manual review required")

    if not publication_eligible(metadata):
        raise ValueError("Artwork rights not approved")

    image_url = metadata.get("primaryImage")

    if not image_url:
        raise ValueError("No downloadable image")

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
        "personal_rating": None,
        "personal_collection": False,
        "personal_selected_at": None,
        "acquisition_method": acquisition_method,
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
