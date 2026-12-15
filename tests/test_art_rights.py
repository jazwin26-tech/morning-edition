import pytest

from morning_paper.art_rights import (
    normalize_rights,
    publication_eligible,
)


@pytest.mark.parametrize(
    "status, review, expected",
    [
        ("public_domain", "not_required", True),
        ("cc0", "not_required", True),
        ("no_known_restrictions", "pending", False),
        ("no_known_restrictions", "approved", True),
        ("no_known_restrictions", "rejected", False),
        ("restricted", "approved", False),
        ("unknown", "approved", False),
        ("invalid_status", "approved", False),
    ],
)
def test_rights_policy(status, review, expected):
    metadata = {
        "rights": {
            "status": status,
            "review_status": review,
        }
    }

    assert publication_eligible(metadata) is expected


def test_missing_rights():
    assert publication_eligible({}) is False


def test_legacy_met():
    metadata = {
        "isPublicDomain": True,
        "institution": "Metropolitan Museum of Art",
    }

    assert normalize_rights(metadata)["status"] == "public_domain"
    assert publication_eligible(metadata) is True


def test_legacy_cleveland():
    metadata = {
        "isPublicDomain": True,
        "provider": "cleveland",
    }

    assert normalize_rights(metadata)["status"] == "cc0"
    assert publication_eligible(metadata) is True


def test_explicit_rights_take_precedence():
    metadata = {
        "isPublicDomain": True,
        "rights": {
            "status": "restricted",
        },
    }

    assert publication_eligible(metadata) is False


def test_stored_eligibility_is_not_authoritative():
    metadata = {
        "rights": {
            "status": "no_known_restrictions",
            "review_status": "pending",
            "eligible_for_publication": True,
        }
    }

    assert publication_eligible(metadata) is False


@pytest.mark.parametrize(
    "metadata",
    [
        {"rights": None},
        {"rights": []},
        {"rights": "CC0"},
        {"rights": {"status": []}},
        {"rights": {"status": {}}},
        {"rights": {"status": None}},
        {
            "rights": {
                "status": "cc0",
                "review_status": [],
            }
        },
        {
            "rights": {
                "status": "public_domain",
                "review_status": "pending",
            }
        },
        {
            "rights": {
                "status": "cc0",
                "review_status": "rejected",
            }
        },
        {
            "isPublicDomain": True,
            "rights": None,
        },
    ],
)
def test_malformed_or_unapproved_rights(metadata):
    assert publication_eligible(metadata) is False
