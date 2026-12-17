"""Determine artwork publication mode."""

from datetime import date

from morning_paper.art_discovery import load_policy


WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def publication_mode(edition_date, *, policy=None):
    """Return the artwork mode for an edition date."""

    if isinstance(edition_date, str):
        edition_date = date.fromisoformat(edition_date)

    if type(edition_date) is not date:
        raise ValueError("Invalid edition date")

    if policy is None:
        policy = load_policy()

    publication = policy["publication"]
    rotation = publication["weekly_rotation"]

    if set(rotation) != set(WEEKDAYS):
        raise ValueError("Rotation must contain all seven weekdays")

    modes = list(rotation.values())

    if any(
        mode not in ("personal", "discovery")
        for mode in modes
    ):
        raise ValueError("Invalid artwork publication mode")

    if modes.count("personal") != publication[
        "personal_artworks_per_week"
    ]:
        raise ValueError("Incorrect personal artwork allocation")

    if modes.count("discovery") != publication[
        "new_artworks_per_week"
    ]:
        raise ValueError("Incorrect discovery artwork allocation")

    weekday = WEEKDAYS[edition_date.weekday()]

    return rotation[weekday]
