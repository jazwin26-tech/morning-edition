from unittest.mock import Mock

import pytest

from morning_paper import cover_discovery


@pytest.fixture
def setup(monkeypatch, tmp_path):
    policy = {
        "collections": {
            "everyday_life": {
                "search_terms": ["reading"],
            },
        },
    }

    search = Mock(return_value={
        "candidates": [
            {"id": "met_1"},
            {"id": "met_2"},
        ],
        "errors": [],
    })

    acquire = Mock(
        return_value=tmp_path / "met_1"
    )

    monkeypatch.setattr(
        cover_discovery,
        "discover_artwork",
        search,
    )

    monkeypatch.setattr(
        cover_discovery,
        "acquire_discovery",
        acquire,
    )

    return policy, search, acquire


def test_successful_discovery(setup):
    policy, search, acquire = setup

    result = cover_discovery.discover_cover(
        "2026-12-16", policy
    )

    assert result.name == "met_1"

    search.assert_called_once_with(
        "everyday_life",
        "reading",
        limit_per_provider=3,
    )

    acquire.assert_called_once_with(
        {"id": "met_1"}
    )


def test_search_failure(setup):
    policy, search, acquire = setup

    search.side_effect = RuntimeError("Network error")

    assert cover_discovery.discover_cover(
        "2026-12-16", policy
    ) is None

    acquire.assert_not_called()


def test_empty_results(setup):
    policy, search, acquire = setup

    search.return_value = {
        "candidates": [],
        "errors": [],
    }

    assert cover_discovery.discover_cover(
        "2026-12-16", policy
    ) is None

    acquire.assert_not_called()


def test_next_candidate(setup, tmp_path):
    policy, search, acquire = setup

    acquire.side_effect = [
        RuntimeError("Download failed"),
        tmp_path / "met_2",
    ]

    result = cover_discovery.discover_cover(
        "2026-12-16", policy
    )

    assert result.name == "met_2"
    assert acquire.call_count == 2


def test_all_acquisitions_fail(setup):
    policy, search, acquire = setup

    acquire.side_effect = RuntimeError(
        "Download failed"
    )

    assert cover_discovery.discover_cover(
        "2026-12-16", policy
    ) is None

    assert acquire.call_count == 2


def test_partial_provider_failure(setup):
    policy, search, acquire = setup

    search.return_value["errors"] = [
        {"provider": "loc", "error": "Timeout"}
    ]

    result = cover_discovery.discover_cover(
        "2026-12-16", policy
    )

    assert result.name == "met_1"
    acquire.assert_called_once()
