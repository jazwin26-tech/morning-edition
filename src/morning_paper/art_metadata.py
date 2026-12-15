from morning_paper.art_rights import normalize_rights, rights_label


def normalize_artwork(metadata):

    name = metadata.get("artistDisplayName") or "Unknown artist"
    prefix = metadata.get("artistPrefix") or ""

    attribution = " ".join(
        part for part in [prefix, name] if part
    )

    title = metadata.get("title") or "Untitled"

    short_title = title.split(" (The Galaxy,")[0].strip('"')

    nationality = metadata.get("artistNationality") or ""
    birth = metadata.get("artistBeginDate") or ""
    death = metadata.get("artistEndDate") or ""

    lifespan = "–".join(
        year for year in [birth, death] if year
    )

    artist_profile = ", ".join(
        part for part in [nationality, lifespan] if part
    )

    contributors = []

    for person in metadata.get("constituents") or []:

        role = person.get("role") or ""
        person_name = person.get("name") or ""

        if role and person_name and role != "Artist":
            contributors.append({
                "role": role,
                "name": person_name
            })

    medium = metadata.get("medium") or ""

    for person in contributors:
        if person["role"] == "Engraver":
            medium += f' by {person["name"]}'

    context = ""

    if "(The Galaxy," in title:
        context = "Published in The Galaxy, an illustrated magazine."

    return {
        "title": short_title,
        "original_title": title,
        "artist": name,
        "attribution": attribution,
        "artist_profile": artist_profile,
        "date": metadata.get("objectDate") or "",
        "medium": medium,
        "contributors": contributors,
        "context": context,
        "institution": metadata.get("institution")
            or metadata.get("repository") or "",
        "rights": normalize_rights(metadata),
        "rights_label": rights_label(metadata),
        "source_url": metadata.get("objectURL") or "",
        "credit_line": metadata.get("creditLine") or ""
    }
