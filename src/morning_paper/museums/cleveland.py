import requests

BASE_URL = (
    "https://openaccess-api.clevelandart.org/api/artworks"
)

INSTITUTION = "Cleveland Museum of Art"


def fetch_artwork(object_id):

    response = requests.get(
        f"{BASE_URL}/{object_id}",
        timeout=30
    )

    response.raise_for_status()

    return response.json()["data"]


from morning_paper.art_rights import normalize_rights


def adapt_artwork(raw):

    creators = raw.get("creators") or []

    artist = next(
        (
            person for person in creators
            if person.get("role") == "artist"
        ),
        creators[0] if creators else {}
    )

    description = artist.get("description") or ""
    name = description.split(" (", 1)[0]

    images = raw.get("images") or {}

    image_url = next(
        (
            images.get(size, {}).get("url")
            for size in ["print", "web"]
            if images.get(size, {}).get("url")
        ),
        None
    )

    metadata = {
        "objectID": raw["id"],
        "provider": "cleveland",
        "title": raw.get("title"),
        "artistDisplayName": name or "Unknown artist",
        "artistPrefix": artist.get("qualifier") or "",
        "artistDisplayBio": description,
        "artistBeginDate": str(
            artist.get("birth_year") or ""
        ),
        "artistEndDate": str(
            artist.get("death_year") or ""
        ),
        "objectDate": raw.get("creation_date"),
        "medium": raw.get("technique"),
        "institution": INSTITUTION,
        "repository": INSTITUTION,
        "objectURL": raw.get("url"),
        "creditLine": raw.get("creditline"),
        "primaryImage": image_url,
        "isPublicDomain": (
            raw.get("share_license_status") == "CC0"
        ),
        "rights_license": raw.get("share_license_status"),
        "artist_biography": artist.get("biography"),
        "artwork_description": raw.get("description"),
        "constituents": [
            {
                "role": person.get("role", "").capitalize(),
                "name": person.get("description", "")
            }
            for person in creators
        ]
    }

    metadata["rights"] = normalize_rights(metadata)
    return metadata


def search_artworks(query, limit=5):
    """Return candidate artwork identifiers."""

    response = requests.get(
        "https://openaccess-api.clevelandart.org/api/artworks/",
        params={
            "q": query,
            "has_image": 1,
            "cc0": 1,
            "limit": limit,
        },
        timeout=30,
    )

    response.raise_for_status()

    return [
        str(record["id"])
        for record in response.json().get("data", [])
        if record.get("id") is not None
    ]
