import json

from pathlib import Path
from morning_paper.art_rights import publication_eligible

ROOT = Path(__file__).resolve().parents[2]
COLLECTION = ROOT / "assets/covers/acquisitions"
REGISTRY = ROOT / "data/art/registry.json"


def synchronize_catalog():

    existing = json.loads(
        REGISTRY.read_text(encoding="utf-8")
    ) if REGISTRY.exists() else []

    catalog = {
        entry["id"]: entry
        for entry in existing
    }

    added = 0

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

        if art_id in catalog:
            continue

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
            "times_featured": 0,
            "last_featured": None
        }

        added += 1

        print(f"Cataloged: {metadata.get('title')}")

    REGISTRY.parent.mkdir(parents=True, exist_ok=True)

    temporary = REGISTRY.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            list(catalog.values()),
            indent=2,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    temporary.replace(REGISTRY)

    print(f"\nNew records: {added}")
    print(f"Total catalog records: {len(catalog)}")


if __name__ == "__main__":
    synchronize_catalog()
