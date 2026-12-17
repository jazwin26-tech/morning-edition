from datetime import date

import pytest

from morning_paper.art_rotation import publication_mode


@pytest.fixture
def policy():
    return {
        "publication": {
            "personal_artworks_per_week": 3,
            "new_artworks_per_week": 4,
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


@pytest.mark.parametrize(
    "edition_date, expected",
    [
        ("2026-12-14", "personal"),
        ("2026-12-15", "discovery"),
        ("2026-12-16", "discovery"),
        ("2026-12-17", "personal"),
        ("2026-12-18", "discovery"),
        ("2026-12-19", "discovery"),
        ("2026-12-20", "personal"),
    ],
)
def test_weekly_rotation(policy, edition_date, expected):
    assert publication_mode(
        edition_date, policy=policy
    ) == expected


def test_date_object(policy):
    assert publication_mode(
        date(2026, 12, 14),
        policy=policy,
    ) == "personal"


def test_missing_weekday(policy):
    del policy["publication"]["weekly_rotation"]["monday"]

    with pytest.raises(ValueError):
        publication_mode("2026-12-14", policy=policy)


def test_invalid_mode(policy):
    policy["publication"]["weekly_rotation"]["monday"] = "random"

    with pytest.raises(ValueError):
        publication_mode("2026-12-14", policy=policy)


def test_incorrect_allocation(policy):
    policy["publication"]["weekly_rotation"]["monday"] = "discovery"

    with pytest.raises(ValueError):
        publication_mode("2026-12-14", policy=policy)


def test_invalid_date(policy):
    with pytest.raises(ValueError):
        publication_mode("not-a-date", policy=policy)
