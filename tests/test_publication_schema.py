"""Tests for publication authority schema validation."""

import pytest

from morning_paper.publication_schema import (
    PublicationSchemaError,
    validate_register,
    load_register,
)


@pytest.fixture
def register():
    return {
        "schema_version": 2,
        "publications": {
            "example_publication": {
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
                "department": "Example Department",
                "publication_id": "example_publication",
                "enabled": True,
            }
        ],
    }


def publication(register):
    return register["publications"]["example_publication"]


def test_valid_register(register):
    assert validate_register(register) == register


@pytest.mark.parametrize("version", [1, 3, "2", True, None])
def test_invalid_schema_version(register, version):
    register["schema_version"] = version

    with pytest.raises(
        PublicationSchemaError,
        match="Unsupported schema version",
    ):
        validate_register(register)


def test_invalid_identifier(register):
    record = register["publications"].pop(
        "example_publication"
    )

    register["publications"]["Invalid Identifier"] = record

    with pytest.raises(
        PublicationSchemaError,
        match="Invalid publication identifier",
    ):
        validate_register(register)


@pytest.mark.parametrize(
    "website",
    [
        "",
        "banana",
        "ftp://example.org",
        "https://",
        "https://example .org",
        "https://user:password@example.org",
    ],
)
def test_invalid_website(register, website):
    publication(register)["website"] = website

    with pytest.raises(
        PublicationSchemaError,
        match="invalid website",
    ):
        validate_register(register)


def test_invalid_publication_status(register):
    publication(register)["status"] = "favorite"

    with pytest.raises(
        PublicationSchemaError,
        match="invalid status",
    ):
        validate_register(register)


def test_active_publication_without_feeds(register):
    publication(register)["feeds"] = []

    with pytest.raises(
        PublicationSchemaError,
        match="no active feeds",
    ):
        validate_register(register)


def test_duplicate_feed_identifier(register):
    publication(register)["feeds"].append({
        "id": "main",
        "url": "https://example.org/another-feed",
        "status": "active",
    })

    with pytest.raises(
        PublicationSchemaError,
        match="duplicate feed identifier",
    ):
        validate_register(register)


def test_duplicate_feed_url(register):
    publication(register)["feeds"].append({
        "id": "secondary",
        "url": "https://example.org/feed",
        "status": "active",
    })

    with pytest.raises(
        PublicationSchemaError,
        match="duplicate feed URL",
    ):
        validate_register(register)


def test_orphaned_reference(register):
    register["department_associations"][0][
        "publication_id"
    ] = "missing_publication"

    with pytest.raises(
        PublicationSchemaError,
        match="Unknown publication reference",
    ):
        validate_register(register)


def test_duplicate_association(register):
    association = register["department_associations"][0]

    register["department_associations"].append(
        association.copy()
    )

    with pytest.raises(
        PublicationSchemaError,
        match="Duplicate department association",
    ):
        validate_register(register)


def test_invalid_enabled_type(register):
    register["department_associations"][0][
        "enabled"
    ] = "true"

    with pytest.raises(
        PublicationSchemaError,
        match="enabled must be Boolean",
    ):
        validate_register(register)


def test_excluded_publication_requires_reason(register):
    publication(register)["status"] = "excluded"

    with pytest.raises(
        PublicationSchemaError,
        match="exclusion reason required",
    ):
        validate_register(register)


def test_excluded_publication_with_active_feed(register):
    record = publication(register)

    record["status"] = "excluded"
    record["exclusion"] = {
        "reason": "User preference"
    }

    with pytest.raises(
        PublicationSchemaError,
        match="excluded publication has active feeds",
    ):
        validate_register(register)


def test_enabled_excluded_publication(register):
    record = publication(register)

    record["status"] = "excluded"
    record["exclusion"] = {
        "reason": "User preference"
    }
    record["feeds"][0]["status"] = "inactive"

    with pytest.raises(
        PublicationSchemaError,
        match="enabled association requires active publication",
    ):
        validate_register(register)


def test_valid_excluded_publication(register):
    record = publication(register)

    record["status"] = "excluded"
    record["exclusion"] = {
        "reason": "User preference"
    }
    record["feeds"][0]["status"] = "inactive"

    register["department_associations"][0][
        "enabled"
    ] = False

    assert validate_register(register) == register


def test_valid_inactive_publication(register):
    record = publication(register)

    record["status"] = "inactive"
    record["feeds"] = []

    register["department_associations"][0][
        "enabled"
    ] = False

    assert validate_register(register) == register


def test_load_register(register, tmp_path):
    import yaml

    path = tmp_path / "publications.yml"

    path.write_text(
        yaml.safe_dump(register),
        encoding="utf-8",
    )

    assert load_register(path) == register


@pytest.mark.parametrize(
    "value",
    [None, "2026-12-16", "2028-02-29"],
)
def test_valid_evaluation_date(register, value):
    publication(register)["evaluation"]["last_checked"] = value

    assert validate_register(register) == register


@pytest.mark.parametrize(
    "value",
    [
        "2026-02-30",
        "2026-02-29",
        "12/16/2026",
        "20261216",
        "",
        20261216,
    ],
)
def test_invalid_evaluation_date(register, value):
    publication(register)["evaluation"]["last_checked"] = value

    with pytest.raises(
        PublicationSchemaError,
        match="invalid evaluation date",
    ):
        validate_register(register)


@pytest.mark.parametrize("value", ["", "   ", 42, []])
def test_invalid_notes(register, value):
    publication(register)["notes"] = value

    with pytest.raises(
        PublicationSchemaError,
        match="invalid notes",
    ):
        validate_register(register)


def test_unexpected_exclusion_metadata(register):
    publication(register)["exclusion"] = {
        "reason": "User preference",
    }

    with pytest.raises(
        PublicationSchemaError,
        match="unexpected exclusion metadata",
    ):
        validate_register(register)


def test_invalid_exclusion_date(register):
    record = publication(register)
    record["status"] = "excluded"
    record["feeds"][0]["status"] = "inactive"
    record["exclusion"] = {
        "reason": "User preference",
        "excluded_at": "2026-02-30",
    }

    register["department_associations"][0]["enabled"] = False

    with pytest.raises(
        PublicationSchemaError,
        match="invalid exclusion date",
    ):
        validate_register(register)


def test_invalid_exclusion_agent(register):
    record = publication(register)
    record["status"] = "excluded"
    record["feeds"][0]["status"] = "inactive"
    record["exclusion"] = {
        "reason": "User preference",
        "excluded_by": 42,
    }

    register["department_associations"][0]["enabled"] = False

    with pytest.raises(
        PublicationSchemaError,
        match="invalid exclusion agent",
    ):
        validate_register(register)


def test_register_rejects_duplicate_yaml_keys(tmp_path):
    from morning_paper.config_yaml import DuplicateKeyError

    path = tmp_path / "publications.yml"

    path.write_text(
        "schema_version: 1\nschema_version: 2\n",
        encoding="utf-8",
    )

    with pytest.raises(DuplicateKeyError):
        load_register(path)
