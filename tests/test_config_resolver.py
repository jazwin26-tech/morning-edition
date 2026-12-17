"""Tests for normalized editorial configuration resolution."""

from copy import deepcopy

import pytest
import yaml

from morning_paper.config_resolver import (
    resolve_editorial,
    load_resolved_editorial,
)

from morning_paper.publication_schema import (
    PublicationSchemaError,
)

from morning_paper.config_integrity import (
    ConfigurationIntegrityError,
)


@pytest.fixture
def editorial():
    return {
        "newspaper": {
            "title": "Example Newspaper",
            "timezone": "America/Denver",
        },
        "editorial_policy": {
            "advertisements": False,
        },
        "departments": [
            {
                "name": "Department A",
                "days": ["monday"],
                "interests": ["history"],
                "sources": [
                    {
                        "name": "Legacy Source",
                        "feed": "https://legacy.example/feed",
                    }
                ],
            },
            {
                "name": "Department B",
                "days": ["tuesday"],
                "interests": ["art"],
                "sources": [],
            },
        ],
    }


@pytest.fixture
def register():
    return {
        "schema_version": 2,
        "publications": {
            "example": {
                "name": "Example Publication",
                "website": "https://example.org",
                "status": "active",
                "feeds": [
                    {
                        "id": "main",
                        "url": "https://example.org/feed",
                        "status": "active",
                    }
                ],
                "evaluation": {
                    "last_checked": None,
                    "reason": None,
                },
                "exclusion": None,
                "notes": None,
            }
        },
        "department_associations": [
            {
                "department": "Department A",
                "publication_id": "example",
                "enabled": True,
            }
        ],
    }


def test_resolves_active_publication(editorial, register):
    result = resolve_editorial(editorial, register)

    assert result["departments"][0]["sources"] == [
        {
            "name": "Example Publication",
            "feed": "https://example.org/feed",
        }
    ]


def test_disabled_association(editorial, register):
    register["department_associations"][0]["enabled"] = False

    result = resolve_editorial(editorial, register)

    assert result["departments"][0]["sources"] == []


@pytest.mark.parametrize(
    "status",
    ["inactive", "registered", "under_evaluation", "excluded"],
)
def test_ineligible_publication(editorial, register, status):
    record = register["publications"]["example"]
    record["status"] = status
    record["feeds"][0]["status"] = "inactive"

    register["department_associations"][0]["enabled"] = False

    if status == "excluded":
        record["exclusion"] = {
            "reason": "User preference",
        }

    result = resolve_editorial(editorial, register)

    assert result["departments"][0]["sources"] == []


def test_inactive_feed_omitted(editorial, register):
    register["publications"]["example"]["feeds"].append({
        "id": "secondary",
        "url": "https://example.org/secondary",
        "status": "inactive",
    })

    result = resolve_editorial(editorial, register)

    assert len(result["departments"][0]["sources"]) == 1


def test_multiple_active_feeds(editorial, register):
    register["publications"]["example"]["feeds"].append({
        "id": "secondary",
        "url": "https://example.org/secondary",
        "status": "active",
    })

    result = resolve_editorial(editorial, register)

    assert [
        source["feed"]
        for source in result["departments"][0]["sources"]
    ] == [
        "https://example.org/feed",
        "https://example.org/secondary",
    ]


def test_shared_publication(editorial, register):
    register["department_associations"].append({
        "department": "Department B",
        "publication_id": "example",
        "enabled": True,
    })

    result = resolve_editorial(editorial, register)

    assert result["departments"][0]["sources"] == (
        result["departments"][1]["sources"]
    )

    assert len(result["departments"][1]["sources"]) == 1


def test_empty_department_preserved(editorial, register):
    result = resolve_editorial(editorial, register)

    assert len(result["departments"]) == 2
    assert result["departments"][1]["name"] == "Department B"
    assert result["departments"][1]["sources"] == []


def test_legacy_sources_replaced(editorial, register):
    result = resolve_editorial(editorial, register)

    names = [
        source["name"]
        for department in result["departments"]
        for source in department["sources"]
    ]

    assert "Legacy Source" not in names


def test_editorial_policy_preserved(editorial, register):
    result = resolve_editorial(editorial, register)

    assert result["newspaper"] == editorial["newspaper"]

    assert result["editorial_policy"] == (
        editorial["editorial_policy"]
    )


def test_department_metadata_preserved(editorial, register):
    result = resolve_editorial(editorial, register)

    for original, resolved in zip(
        editorial["departments"],
        result["departments"],
    ):
        assert original["name"] == resolved["name"]
        assert original["days"] == resolved["days"]
        assert original["interests"] == resolved["interests"]


def test_inputs_not_modified(editorial, register):
    original_editorial = deepcopy(editorial)
    original_register = deepcopy(register)

    resolve_editorial(editorial, register)

    assert editorial == original_editorial
    assert register == original_register


def test_resolved_copy_is_independent(editorial, register):
    result = resolve_editorial(editorial, register)

    result["departments"][0]["interests"].append("science")

    result["newspaper"]["title"] = "Changed Title"

    result["departments"][0]["sources"][0]["name"] = "Changed"

    assert editorial["departments"][0]["interests"] == [
        "history"
    ]

    assert editorial["newspaper"]["title"] == "Example Newspaper"

    assert register["publications"]["example"]["name"] == (
        "Example Publication"
    )


def test_deterministic_resolution(editorial, register):
    first = resolve_editorial(editorial, register)
    second = resolve_editorial(editorial, register)

    assert first == second


def test_invalid_register_rejected(editorial, register):
    register["schema_version"] = 99

    with pytest.raises(PublicationSchemaError):
        resolve_editorial(editorial, register)


def test_unknown_department_rejected(editorial, register):
    register["department_associations"][0]["department"] = (
        "Unknown Department"
    )

    with pytest.raises(ConfigurationIntegrityError):
        resolve_editorial(editorial, register)


def test_load_resolved_editorial(editorial, register, tmp_path):
    editorial_path = tmp_path / "editorial.yml"
    publications_path = tmp_path / "publications.yml"

    editorial_path.write_text(
        yaml.safe_dump(editorial),
        encoding="utf-8",
    )

    publications_path.write_text(
        yaml.safe_dump(register),
        encoding="utf-8",
    )

    result = load_resolved_editorial(
        editorial_path,
        publications_path,
    )

    assert result == resolve_editorial(editorial, register)
