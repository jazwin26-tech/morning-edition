"""Coordinate discovery for newspaper covers."""

import logging

from datetime import date

from morning_paper.art_discovery import discover_artwork
from morning_paper.automatic_acquisition import acquire_discovery

log = logging.getLogger(__name__)


def discover_cover(edition_date, policy):
    """Attempt to acquire one new cover artwork."""

    day = date.fromisoformat(edition_date)
    collections = list(policy["collections"])

    if not collections:
        return None

    index = day.toordinal()
    collection = collections[index % len(collections)]

    terms = policy["collections"][collection]["search_terms"]

    if not terms:
        return None

    query = terms[(index // len(collections)) % len(terms)]

    log.info(
        "Discovering cover: %s / %s",
        collection,
        query,
    )

    try:
        result = discover_artwork(
            collection,
            query,
            limit_per_provider=3,
        )
    except Exception:
        log.exception("Cover discovery failed")
        return None

    for error in result["errors"]:
        log.warning("Institutional discovery error: %s", error)

    for candidate in result["candidates"]:
        try:
            return acquire_discovery(candidate)
        except Exception:
            log.exception(
                "Could not acquire %s",
                candidate["id"],
            )

    return None
