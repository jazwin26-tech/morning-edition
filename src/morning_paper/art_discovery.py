"""Policy-driven artwork discovery."""

from pathlib import Path

from .config_yaml import load_yaml

from morning_paper.art_rights import normalize_rights


from .storage import PROJECT_ROOT, storage_root

ROOT = storage_root()


def load_policy():
    path = PROJECT_ROOT / "art_editorial.yml"

    return load_yaml(path)


def discovery_eligible(metadata, policy):
    """Determine eligibility for routine discovery."""

    rights = normalize_rights(metadata)

    allowed_rights = policy["discovery"]["eligible_rights"]

    if rights["status"] not in allowed_rights:
        return False

    if not rights["eligible_for_publication"]:
        return False

    if policy["discovery"]["require_downloadable_image"]:
        image_url = metadata.get("primaryImage")

        if not isinstance(image_url, str):
            return False

        if not image_url.startswith("https://"):
            return False

    return True


def artwork_identifier(metadata):
    """Return a provider-qualified artwork identifier."""

    import re

    provider = metadata.get("provider")
    object_id = metadata.get("objectID")

    if not isinstance(provider, str):
        raise ValueError("Missing artwork provider")

    if object_id is None:
        raise ValueError("Missing artwork identifier")

    identifier = f"{provider}_{object_id}"

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+", identifier
    ):
        raise ValueError("Invalid artwork identifier")

    return identifier


def collection_eligible(
    metadata,
    policy,
    *,
    acquired_ids,
    declined_ids,
    seen_ids,
):
    """Filter artwork using collection history."""

    identifier = artwork_identifier(metadata)

    settings = policy["discovery"]

    if identifier in seen_ids:
        return False

    if settings["exclude_previously_declined"]:
        if identifier in declined_ids:
            return False

    if settings["exclude_previously_acquired"]:
        if identifier in acquired_ids:
            return False

    return True


def load_collection_memory():
    """Load acquired and declined artwork identifiers."""

    import json

    acquired_ids = set()
    declined_ids = set()

    registry = ROOT / "data/art/registry.json"

    if registry.exists():
        records = json.loads(
            registry.read_text(encoding="utf-8")
        )

        for record in records:
            acquired_ids.add(record["id"])

    collection = ROOT / "assets/covers/acquisitions"

    if collection.exists():
        for folder in collection.iterdir():
            if (
                folder.is_dir()
                and not folder.name.startswith(".")
                and (folder / "metadata.json").is_file()
            ):
                acquired_ids.add(folder.name)

    queue = ROOT / "data/art/review_queue"

    for path in queue.glob("*.json"):
        record = json.loads(
            path.read_text(encoding="utf-8")
        )

        if record["collection_status"] == "declined":
            declined_ids.add(record["id"])

    return {
        "acquired_ids": acquired_ids,
        "declined_ids": declined_ids,
    }


from morning_paper.museums import (
    met,
    cleveland,
    loc,
)


PROVIDERS = {
    "met": met,
    "cleveland": cleveland,
    "loc": loc,
}


def discover_artwork(
    collection,
    query,
    *,
    limit_per_provider=3,
):
    """Discover rights-screened artwork across institutions."""

    policy = load_policy()
    memory = load_collection_memory()

    if collection not in policy["collections"]:
        raise ValueError("Unknown artistic collection")

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query is required")

    if not 1 <= limit_per_provider <= 10:
        raise ValueError("Search limit must be 1-10")

    candidates = []
    errors = []
    seen_ids = set()
    seen_images = set()

    for provider in policy["discovery"]["providers"]:

        adapter = PROVIDERS[provider]

        try:
            identifiers = adapter.search_artworks(
                query,
                limit=limit_per_provider,
            )

        except Exception as error:
            errors.append({
                "provider": provider,
                "stage": "search",
                "error": str(error),
            })

            continue

        for identifier in identifiers[:limit_per_provider]:

            try:
                raw = adapter.fetch_artwork(identifier)
                metadata = adapter.adapt_artwork(raw)

                if metadata.get("provider") != provider:
                    raise ValueError("Provider mismatch")

                art_id = artwork_identifier(metadata)

                if not discovery_eligible(
                    metadata, policy
                ):
                    continue

                if not collection_eligible(
                    metadata,
                    policy,
                    acquired_ids=memory["acquired_ids"],
                    declined_ids=memory["declined_ids"],
                    seen_ids=seen_ids,
                ):
                    continue

                image_url = metadata.get("primaryImage")

                if image_url in seen_images:
                    continue

                seen_ids.add(art_id)
                seen_images.add(image_url)

                candidates.append({
                    "id": art_id,
                    "provider": provider,
                    "collection": collection,
                    "search_query": query,
                    "metadata": metadata,
                    "source_metadata": raw,
                })

            except Exception as error:
                errors.append({
                    "provider": provider,
                    "stage": "record",
                    "identifier": identifier,
                    "error": str(error),
                })

    return {
        "candidates": candidates,
        "errors": errors,
    }
