"""Apply artwork publication selection policy."""


def choose_local_artwork(
    candidates,
    history,
    edition_date,
    mode,
    *,
    allow_fallback=True,
):
    """Choose an eligible artwork from local candidates."""

    if mode not in ("personal", "discovery"):
        raise ValueError("Unknown publication mode")

    existing = history.get(edition_date)

    for candidate in candidates:
        if candidate[0]["id"] == existing:
            return candidate

    def priority(candidate):
        art_id = candidate[0]["id"]

        dates = [
            day
            for day, featured_id in history.items()
            if featured_id == art_id
        ]

        return (
            len(dates),
            max(dates, default=""),
            art_id,
        )

    if mode == "personal":
        preferred = [
            candidate
            for candidate in candidates
            if candidate[2].get("personal_collection") is True
        ]

    else:
        published = set(history.values())

        preferred = [
            candidate
            for candidate in candidates
            if candidate[2].get("acquisition_method")
            == "automatic_discovery"
            and candidate[0]["id"] not in published
        ]

    if preferred:
        return min(preferred, key=priority)

    if allow_fallback and candidates:
        return min(candidates, key=priority)

    return None
