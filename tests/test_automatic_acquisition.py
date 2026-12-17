from unittest.mock import Mock

import pytest

from morning_paper import automatic_acquisition as auto


@pytest.fixture
def discovery(monkeypatch, tmp_path):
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

    memory = {
        "acquired_ids": set(),
        "declined_ids": set(),
    }

    candidate = {
        "id": "met_123",
        "provider": "met",
        "collection": "everyday_life",
        "search_query": "reading",
        "source_metadata": {"objectID": 123},
        "metadata": {
            "provider": "met",
            "objectID": 123,
            "title": "Woman Reading",
            "primaryImage": "https://example.com/art.jpg",
            "rights": {
                "status": "public_domain",
                "review_status": "not_required",
            },
        },
    }

    monkeypatch.setattr(
        auto, "load_policy", lambda: policy
    )

    monkeypatch.setattr(
        auto, "load_collection_memory", lambda: memory
    )

    acquire = Mock(return_value=tmp_path / "met_123")
    synchronize = Mock()

    monkeypatch.setattr(
        auto, "acquire_artwork", acquire
    )

    monkeypatch.setattr(
        auto, "synchronize_catalog", synchronize
    )

    return candidate, memory, acquire, synchronize


def test_automatic_acquisition(discovery):
    candidate, memory, acquire, synchronize = discovery

    result = auto.acquire_discovery(candidate)

    assert result.name == "met_123"

    acquire.assert_called_once()
    synchronize.assert_called_once_with()

    args, kwargs = acquire.call_args

    assert kwargs["acquisition_method"] == (
        "automatic_discovery"
    )

    assert args[2]["discovery_collection"] == (
        "everyday_life"
    )

    assert args[2]["discovery_query"] == "reading"

    assert "discovery_query" not in candidate["metadata"]


@pytest.mark.parametrize(
    "memory_field",
    ["acquired_ids", "declined_ids"],
)
def test_excluded_candidate(discovery, memory_field):
    candidate, memory, acquire, synchronize = discovery

    memory[memory_field].add("met_123")

    with pytest.raises(ValueError):
        auto.acquire_discovery(candidate)

    acquire.assert_not_called()
    synchronize.assert_not_called()


def test_ineligible_rights(discovery):
    candidate, memory, acquire, synchronize = discovery

    candidate["metadata"]["rights"]["status"] = "restricted"

    with pytest.raises(ValueError):
        auto.acquire_discovery(candidate)

    acquire.assert_not_called()


def test_identity_mismatch(discovery):
    candidate, memory, acquire, synchronize = discovery

    candidate["id"] = "met_999"

    with pytest.raises(ValueError):
        auto.acquire_discovery(candidate)

    acquire.assert_not_called()


def test_failed_download(discovery):
    candidate, memory, acquire, synchronize = discovery

    acquire.side_effect = RuntimeError("Download failed")

    with pytest.raises(RuntimeError):
        auto.acquire_discovery(candidate)

    synchronize.assert_not_called()
