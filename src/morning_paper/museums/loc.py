"""Library of Congress metadata adapter."""

import re
from urllib.parse import urlparse

import requests

from morning_paper.art_rights import normalize_rights


def text_value(value):
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, list):
        return "; ".join(
            part.strip()
            for part in value
            if isinstance(part, str) and part.strip()
        )

    return ""


def fetch_artwork(object_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(object_id)):
        raise ValueError("Invalid LOC identifier")

    response = requests.get(
        f"https://www.loc.gov/item/{object_id}/",
        params={"fo": "json"},
        timeout=(10, 60),
    )

    response.raise_for_status()
    return response.json()


def select_image(record):
    for resource in record.get("resources", []):
        candidates = []

        for group in resource.get("files", []):
            for file in group:
                if (
                    file.get("mimetype") == "image/jpeg"
                    and file.get("url")
                    and urlparse(file["url"]).scheme == "https"
                    and isinstance(file.get("width"), int)
                    and isinstance(file.get("height"), int)
                    and file["width"] > 0
                    and file["height"] > 0
                ):
                    candidates.append(file)

        if candidates:
            return max(
                candidates,
                key=lambda file: file["width"] * file["height"]
            )

    return {}


def adapt_artwork(record):
    item = record["item"]

    url = text_value(item.get("url")) or text_value(item.get("id"))

    object_id = text_value(item.get("control_number"))

    if not object_id:
        match = re.search(
            r"/item/([A-Za-z0-9_-]+)/?$",
            urlparse(url).path
        )

        if not match:
            raise ValueError("Missing LOC identifier")

        object_id = match.group(1)

    advisory = text_value(item.get("rights_advisory"))
    information = text_value(item.get("rights_information"))

    statements = [s for s in [advisory, information] if s]

    status = "unknown"

    if (
        item.get("access_restricted") is True
        or item.get("display_offsite") is False
        or record.get("unrestricted") is False
    ):
        status = "restricted"

    elif statements and all(
        s.casefold().rstrip(".")
        == "no known restrictions on publication"
        for s in statements
    ):
        status = "no_known_restrictions"

    image = select_image(record)

    metadata = {
        "objectID": object_id,
        "provider": "loc",
        "title": text_value(item.get("title")),
        "artistDisplayName": (
            text_value(item.get("contributor_names"))
            or "Unknown"
        ),
        "objectDate": (
            text_value(item.get("created_published"))
            or text_value(item.get("date"))
        ),
        "medium": text_value(item.get("medium")),
        "institution": "Library of Congress",
        "repository": text_value(item.get("repository")),
        "objectURL": url,
        "primaryImage": image.get("url", ""),
        "image_width": image.get("width"),
        "image_height": image.get("height"),
        "image_mimetype": image.get("mimetype"),
        "artwork_description": (
            text_value(item.get("summary"))
            or text_value(item.get("notes"))
        ),
        "creditLine": "Library of Congress",
        "rights": {
            "status": status,
            "statement": advisory or information,
            "source": "Library of Congress",
            "review_status": "pending",
        },
    }

    metadata["rights"] = normalize_rights(metadata)

    return metadata


def search_artworks(query, limit=5):
    """Return candidate LOC artwork identifiers."""

    import re

    response = requests.get(
        "https://www.loc.gov/photos/",
        params={
            "q": query,
            "fo": "json",
            "c": limit,
        },
        timeout=(10, 90),
    )

    response.raise_for_status()

    identifiers = []

    for record in response.json().get("results", []):

        if record.get("access_restricted") is True:
            continue

        if record.get("unrestricted") is False:
            continue

        url = record.get("url") or record.get("id") or ""

        if not isinstance(url, str):
            continue

        match = re.fullmatch(
            r"https?://(?:www\.)?loc\.gov/item/([A-Za-z0-9_-]+)/?",
            url,
        )

        if not match:
            continue

        identifier = match.group(1)

        if identifier not in identifiers:
            identifiers.append(identifier)

    return identifiers[:limit]
