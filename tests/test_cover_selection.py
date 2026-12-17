import pytest

from morning_paper.cover_selection import choose_local_artwork


@pytest.fixture
def candidates():
    return [
        (
            {"id": "met_1"},
            "image1.jpg",
            {
                "personal_collection": True,
                "acquisition_method": "manual",
            },
        ),
        (
            {"id": "met_2"},
            "image2.jpg",
            {
                "personal_collection": True,
                "acquisition_method": "manual",
            },
        ),
        (
            {"id": "cleveland_3"},
            "image3.jpg",
            {
                "personal_collection": False,
                "acquisition_method": "automatic_discovery",
            },
        ),
    ]


def test_personal_day(candidates):
    result = choose_local_artwork(
        candidates, {}, "2026-12-17", "personal"
    )

    assert result[0]["id"] == "met_1"


def test_discovery_day(candidates):
    result = choose_local_artwork(
        candidates, {}, "2026-12-16", "discovery"
    )

    assert result[0]["id"] == "cleveland_3"


def test_personal_rotation(candidates):
    history = {"2026-12-14": "met_1"}

    result = choose_local_artwork(
        candidates, history, "2026-12-17", "personal"
    )

    assert result[0]["id"] == "met_2"


def test_same_day_consistency(candidates):
    history = {"2026-12-16": "met_1"}

    result = choose_local_artwork(
        candidates, history, "2026-12-16", "discovery"
    )

    assert result[0]["id"] == "met_1"


def test_published_discovery_excluded(candidates):
    history = {"2026-12-15": "cleveland_3"}

    result = choose_local_artwork(
        candidates,
        history,
        "2026-12-16",
        "discovery",
        allow_fallback=False,
    )

    assert result is None


def test_discovery_fallback(candidates):
    history = {"2026-12-15": "cleveland_3"}

    result = choose_local_artwork(
        candidates, history, "2026-12-16", "discovery"
    )

    assert result[0]["id"] == "met_1"


def test_personal_fallback(candidates):
    result = choose_local_artwork(
        candidates[2:], {}, "2026-12-17", "personal"
    )

    assert result[0]["id"] == "cleveland_3"


def test_empty_collection():
    assert choose_local_artwork(
        [], {}, "2026-12-16", "discovery"
    ) is None


def test_invalid_mode(candidates):
    with pytest.raises(ValueError):
        choose_local_artwork(
            candidates, {}, "2026-12-16", "random"
        )
