import pytest

from morning_paper.art_discovery import discovery_eligible


@pytest.fixture
def policy():
    return {
        "discovery": {
            "eligible_rights": [
                "public_domain",
                "cc0",
            ],
            "require_downloadable_image": True,
        }
    }


@pytest.mark.parametrize(
    "status,expected",
    [
        ("public_domain", True),
        ("cc0", True),
        ("no_known_restrictions", False),
        ("restricted", False),
        ("unknown", False),
    ],
)
def test_discovery_rights(policy, status, expected):
    metadata = {
        "primaryImage": "https://example.com/art.jpg",
        "rights": {
            "status": status,
            "review_status": "approved",
        },
    }

    assert discovery_eligible(
        metadata, policy
    ) is expected


@pytest.mark.parametrize(
    "image_url",
    [
        "",
        None,
        "http://example.com/art.jpg",
        "invalid-url",
    ],
)
def test_invalid_image(policy, image_url):
    metadata = {
        "primaryImage": image_url,
        "rights": {
            "status": "cc0",
            "review_status": "not_required",
        },
    }

    assert not discovery_eligible(metadata, policy)


def test_pending_rights(policy):
    metadata = {
        "primaryImage": "https://example.com/art.jpg",
        "rights": {
            "status": "public_domain",
            "review_status": "pending",
        },
    }

    assert not discovery_eligible(metadata, policy)


from morning_paper.art_discovery import (
    artwork_identifier,
    collection_eligible,
)


def test_provider_namespace():
    met = {
        "provider": "met",
        "objectID": 123,
    }

    cleveland = {
        "provider": "cleveland",
        "objectID": 123,
    }

    assert artwork_identifier(met) == "met_123"

    assert artwork_identifier(cleveland) == (
        "cleveland_123"
    )

    assert artwork_identifier(met) != (
        artwork_identifier(cleveland)
    )


@pytest.mark.parametrize(
    "acquired,declined,seen,expected",
    [
        (False, False, False, True),
        (True, False, False, False),
        (False, True, False, False),
        (False, False, True, False),
        (True, True, True, False),
    ],
)
def test_collection_filtering(
    acquired,
    declined,
    seen,
    expected,
):
    metadata = {
        "provider": "met",
        "objectID": 123,
    }

    policy = {
        "discovery": {
            "exclude_previously_declined": True,
            "exclude_previously_acquired": True,
        }
    }

    identifier = "met_123"

    result = collection_eligible(
        metadata,
        policy,
        acquired_ids={identifier} if acquired else set(),
        declined_ids={identifier} if declined else set(),
        seen_ids={identifier} if seen else set(),
    )

    assert result is expected


def test_missing_identifier():
    with pytest.raises(ValueError):
        artwork_identifier({"provider": "met"})


import json

from morning_paper import art_discovery


def test_empty_collection_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(
        art_discovery, "ROOT", tmp_path
    )

    assert art_discovery.load_collection_memory() == {
        "acquired_ids": set(),
        "declined_ids": set(),
    }


def test_collection_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(
        art_discovery, "ROOT", tmp_path
    )

    registry = tmp_path / "data/art/registry.json"
    registry.parent.mkdir(parents=True)

    registry.write_text(json.dumps([
        {"id": "met_123"},
        {"id": "met_456"},
    ]))

    collection = (
        tmp_path / "assets/covers/acquisitions"
    )

    for identifier in [
        "met_123",
        "cleveland_789",
        ".acquiring-temporary",
    ]:
        folder = collection / identifier
        folder.mkdir(parents=True)

        (folder / "metadata.json").write_text("{}")

    queue = tmp_path / "data/art/review_queue"
    queue.mkdir(parents=True)

    decisions = {
        "loc_001": "declined",
        "loc_002": "accepted",
        "loc_003": "pending",
    }

    for identifier, status in decisions.items():
        record = {
            "id": identifier,
            "collection_status": status,
        }

        (queue / f"{identifier}.json").write_text(
            json.dumps(record)
        )

    memory = art_discovery.load_collection_memory()

    assert memory["acquired_ids"] == {
        "met_123",
        "met_456",
        "cleveland_789",
    }

    assert memory["declined_ids"] == {
        "loc_001",
    }


from unittest.mock import Mock


def test_federated_discovery(monkeypatch):

    policy = {
        "collections": {
            "everyday_life": {},
        },
        "discovery": {
            "providers": ["met", "cleveland", "loc"],
            "eligible_rights": ["public_domain", "cc0"],
            "require_downloadable_image": True,
            "exclude_previously_acquired": True,
            "exclude_previously_declined": True,
        },
    }

    monkeypatch.setattr(
        art_discovery,
        "load_policy",
        lambda: policy,
    )

    monkeypatch.setattr(
        art_discovery,
        "load_collection_memory",
        lambda: {
            "acquired_ids": {"met_1"},
            "declined_ids": {"met_2"},
        },
    )

    def make_metadata(provider, identifier, status):
        return {
            "provider": provider,
            "objectID": identifier,
            "title": f"Artwork {identifier}",
            "primaryImage": f"https://example.com/{provider}_{identifier}.jpg",
            "rights": {
                "status": status,
                "review_status": "not_required",
            },
        }

    met_adapter = Mock()

    met_adapter.search_artworks.return_value = [
        "1", "2", "3", "3", "4"
    ]

    met_adapter.fetch_artwork.side_effect = (
        lambda identifier: make_metadata(
            "met",
            identifier,
            "unknown" if identifier == "4"
            else "public_domain",
        )
    )

    met_adapter.adapt_artwork.side_effect = lambda raw: raw

    cleveland_adapter = Mock()

    cleveland_adapter.search_artworks.return_value = [
        "10"
    ]

    cleveland_adapter.fetch_artwork.return_value = (
        make_metadata("cleveland", "10", "cc0")
    )

    cleveland_adapter.adapt_artwork.side_effect = (
        lambda raw: raw
    )

    loc_adapter = Mock()

    loc_adapter.search_artworks.side_effect = (
        ConnectionError("Institution unavailable")
    )

    monkeypatch.setattr(
        art_discovery,
        "PROVIDERS",
        {
            "met": met_adapter,
            "cleveland": cleveland_adapter,
            "loc": loc_adapter,
        },
    )

    result = art_discovery.discover_artwork(
        "everyday_life",
        "reading",
        limit_per_provider=5,
    )

    assert [
        candidate["id"]
        for candidate in result["candidates"]
    ] == [
        "met_3",
        "cleveland_10",
    ]

    assert len(result["errors"]) == 1
    assert result["errors"][0]["provider"] == "loc"

    for candidate in result["candidates"]:
        assert candidate["collection"] == "everyday_life"
        assert candidate["search_query"] == "reading"


def test_duplicate_images(monkeypatch):

    policy = {
        "collections": {
            "everyday_life": {},
        },
        "discovery": {
            "providers": ["met"],
            "eligible_rights": ["public_domain", "cc0"],
            "require_downloadable_image": True,
            "exclude_previously_acquired": True,
            "exclude_previously_declined": True,
        },
    }

    monkeypatch.setattr(
        art_discovery,
        "load_policy",
        lambda: policy,
    )

    monkeypatch.setattr(
        art_discovery,
        "load_collection_memory",
        lambda: {
            "acquired_ids": set(),
            "declined_ids": set(),
        },
    )

    adapter = Mock()

    adapter.search_artworks.return_value = [
        "4638", "4639", "4640", "5000"
    ]

    def make_record(identifier):
        image = (
            "different.jpg"
            if identifier == "5000"
            else "ADA5456.jpg"
        )

        return {
            "provider": "met",
            "objectID": identifier,
            "title": f"Artwork {identifier}",
            "primaryImage": (
                f"https://example.com/{image}"
            ),
            "rights": {
                "status": "public_domain",
                "review_status": "not_required",
            },
        }

    adapter.fetch_artwork.side_effect = make_record
    adapter.adapt_artwork.side_effect = lambda raw: raw

    monkeypatch.setattr(
        art_discovery,
        "PROVIDERS",
        {"met": adapter},
    )

    result = art_discovery.discover_artwork(
        "everyday_life",
        "reading",
        limit_per_provider=4,
    )

    assert [
        candidate["id"]
        for candidate in result["candidates"]
    ] == [
        "met_4638",
        "met_5000",
    ]

    assert result["errors"] == []
