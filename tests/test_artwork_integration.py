import json

from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from morning_paper import artwork
from morning_paper import art_discovery
from morning_paper import cover_discovery


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(artwork, "ROOT", tmp_path)

    history_path = (
        tmp_path / "data/art/publication_history.json"
    )

    history_path.parent.mkdir(parents=True)
    history_path.write_text("{}")

    policy = {
        "publication": {
            "personal_artworks_per_week": 3,
            "new_artworks_per_week": 4,
            "fallback_to_existing": True,
            "weekly_rotation": {
                "monday": "personal",
                "tuesday": "discovery",
                "wednesday": "discovery",
                "thursday": "personal",
                "friday": "discovery",
                "saturday": "discovery",
                "sunday": "personal",
            },
        },
    }

    personal = (
        {"id": "met_1"},
        tmp_path / "met_1/original.jpg",
        {
            "personal_collection": True,
            "acquisition_method": "manual",
        },
    )

    discovery = (
        {"id": "met_2"},
        tmp_path / "met_2/original.jpg",
        {
            "personal_collection": False,
            "acquisition_method": "automatic_discovery",
        },
    )

    inventory = [personal]

    monkeypatch.setattr(
        artwork,
        "load_eligible_artwork",
        lambda: list(inventory),
    )

    monkeypatch.setattr(
        art_discovery,
        "load_policy",
        lambda: policy,
    )

    search = Mock(return_value=None)

    monkeypatch.setattr(
        cover_discovery,
        "discover_cover",
        search,
    )

    return SimpleNamespace(
        history=history_path,
        policy=policy,
        personal=personal,
        discovery=discovery,
        inventory=inventory,
        search=search,
    )


def edition(day):
    return SimpleNamespace(
        date=date.fromisoformat(day)
    )


def test_personal_day(setup):
    image, metadata = artwork.select_artwork(
        edition("2026-12-17")
    )

    assert image == setup.personal[1]
    setup.search.assert_not_called()


def test_existing_discovery(setup):
    setup.inventory.append(setup.discovery)

    image, metadata = artwork.select_artwork(
        edition("2026-12-16")
    )

    assert image == setup.discovery[1]
    setup.search.assert_not_called()


def test_live_discovery(setup):
    def acquire(day, policy):
        setup.inventory.append(setup.discovery)
        return setup.discovery[1].parent

    setup.search.side_effect = acquire

    image, metadata = artwork.select_artwork(
        edition("2026-12-16")
    )

    assert image == setup.discovery[1]
    setup.search.assert_called_once()


def test_discovery_fallback(setup):
    image, metadata = artwork.select_artwork(
        edition("2026-12-16")
    )

    assert image == setup.personal[1]
    setup.search.assert_called_once()


def test_same_day_consistency(setup):
    setup.history.write_text(json.dumps({
        "2026-12-16": "met_1",
    }))

    setup.inventory.append(setup.discovery)

    image, metadata = artwork.select_artwork(
        edition("2026-12-16")
    )

    assert image == setup.personal[1]
    setup.search.assert_not_called()


def test_fallback_disabled(setup):
    setup.policy["publication"][
        "fallback_to_existing"
    ] = False

    with pytest.raises(ValueError):
        artwork.select_artwork(
            edition("2026-12-16")
        )


def test_empty_inventory(setup):
    setup.inventory.clear()

    with pytest.raises(ValueError):
        artwork.select_artwork(
            edition("2026-12-17")
        )

    setup.search.assert_not_called()


def test_selection_does_not_record_publication(setup):
    artwork.select_artwork(
        edition("2026-12-17")
    )

    assert json.loads(
        setup.history.read_text()
    ) == {}
