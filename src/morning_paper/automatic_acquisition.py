"""Acquire eligible artwork from discovery results."""

from morning_paper.acquisition import acquire_artwork
from morning_paper.art_catalog import synchronize_catalog

from morning_paper.art_discovery import (
    load_policy,
    load_collection_memory,
    artwork_identifier,
    discovery_eligible,
    collection_eligible,
)


def acquire_discovery(candidate):
    """Validate and acquire a discovered artwork."""

    policy = load_policy()
    memory = load_collection_memory()

    metadata = candidate["metadata"]
    provider = candidate["provider"]
    art_id = artwork_identifier(metadata)

    if candidate["id"] != art_id:
        raise ValueError("Candidate identity mismatch")

    if metadata.get("provider") != provider:
        raise ValueError("Candidate provider mismatch")

    if provider not in policy["discovery"]["providers"]:
        raise ValueError("Provider not approved")

    if candidate["collection"] not in policy["collections"]:
        raise ValueError("Unknown artistic collection")

    if not discovery_eligible(metadata, policy):
        raise ValueError("Candidate not eligible")

    if not collection_eligible(
        metadata,
        policy,
        acquired_ids=memory["acquired_ids"],
        declined_ids=memory["declined_ids"],
        seen_ids=set(),
    ):
        raise ValueError("Candidate not eligible for acquisition")

    metadata = dict(metadata)
    metadata["discovery_collection"] = candidate["collection"]
    metadata["discovery_query"] = candidate["search_query"]

    folder = acquire_artwork(
        provider,
        candidate["source_metadata"],
        metadata,
        acquisition_method="automatic_discovery",
    )

    synchronize_catalog()

    return folder
