"""Maintain the artwork publication catalog."""

import json

from pathlib import Path

from morning_paper.art_rights import publication_eligible

from .storage import storage_root

ROOT = storage_root()
COLLECTION = ROOT / "assets/covers/acquisitions"
REGISTRY = ROOT / "data/art/registry.json"


def synchronize_catalog():
    existing = json.loads(
        REGISTRY.read_text(encoding="utf-8")
    ) if REGISTRY.exists() else []

    previous = {
        entry["id"]: entry
        for entry in existing
    }

    catalog = {}
    added = 0
    updated = 0

    for folder in sorted(COLLECTION.iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue

        metadata_path = folder / "metadata.json"
        image_path = folder / "original.jpg"

        if not metadata_path.is_file():
            continue

        if not image_path.is_file():
            continue

        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        if not publication_eligible(metadata):
            continue

        art_id = folder.name
        old = previous.get(art_id, {})

        catalog[art_id] = {
            "id": art_id,
            "title": metadata.get("title"),
            "artist": metadata.get("artistDisplayName"),
            "date": metadata.get("objectDate"),
            "medium": metadata.get("medium"),
            "institution": metadata.get("institution"),
            "image": str(image_path.relative_to(ROOT)),
            "metadata": str(metadata_path.relative_to(ROOT)),
            "collection": metadata.get(
                "collection", "unclassified"
            ),
            "personal_collection": (
                metadata.get("personal_collection") is True
            ),
            "personal_selected_at": metadata.get(
                "personal_selected_at"
            ),
            "personal_rating": metadata.get(
                "personal_rating"
            ),
            "acquisition_method": metadata.get(
                "acquisition_method"
            ),
            "times_featured": old.get("times_featured", 0),
            "last_featured": old.get("last_featured"),
        }

        if art_id not in previous:
            added += 1
        elif catalog[art_id] != old:
            updated += 1

    REGISTRY.parent.mkdir(parents=True, exist_ok=True)

    temporary = REGISTRY.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            list(catalog.values()),
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    temporary.replace(REGISTRY)

    print(f"New records: {added}")
    print(f"Updated records: {updated}")
    print(f"Excluded records: {len(previous.keys() - catalog.keys())}")
    print(f"Total catalog records: {len(catalog)}")
