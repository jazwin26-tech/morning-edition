"""Metropolitan Museum of Art metadata adapter."""

import requests

from morning_paper.art_rights import normalize_rights

BASE_URL = (
    "https://collectionapi.metmuseum.org"
    "/public/collection/v1/objects"
)


def fetch_artwork(object_id):
    object_id = str(object_id)

    if not object_id.isdigit():
        raise ValueError("Invalid Met object identifier")

    response = requests.get(
        f"{BASE_URL}/{object_id}",
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


def adapt_artwork(raw):
    metadata = dict(raw)

    metadata["provider"] = "met"
    metadata["institution"] = "Metropolitan Museum of Art"
    metadata["rights"] = normalize_rights(metadata)

    return metadata


SEARCH_URL = (
    "https://collectionapi.metmuseum.org"
    "/public/collection/v1.1/search"
)


def search_artworks(query, limit=5):
    """Return candidate artwork identifiers."""

    response = requests.get(
        SEARCH_URL,
        params={
            "q": query,
            "hasImages": "true",
            "isPublicDomain": "true",
            "offset": 0,
            "limit": limit,
        },
        timeout=30,
    )

    response.raise_for_status()

    identifiers = response.json().get("objectIDs") or []

    return [
        str(identifier)
        for identifier in identifiers[:limit]
    ]
