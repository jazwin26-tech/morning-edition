"""Tests for cross-document configuration integrity."""

import pytest
import yaml

from morning_paper.config_integrity import (
    ConfigurationIntegrityError,
    validate_department_references,
    validate_configuration_relationships,
)


@pytest.fixture
def editorial():
    return {
        "departments": [
            {"name": "Department A"},
            {"name": "Department B"},
        ]
    }


@pytest.fixture
def register():
    return {
        "schema_version": 2,
        "publications": {
            "example": {
                "name": "Example Publication",
                "website": "https://example.org",
                "status": "inactive",
                "feeds": [],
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
                "enabled": False,
            }
        ],
    }


def test_valid_relationships(editorial, register):
    result = validate_department_references(
        editorial, register
    )

    assert result == {
        "departments": 2,
        "publications": 1,
        "associations": 1,
        "enabled_associations": 0,
    }


def test_unknown_department(editorial, register):
    register["department_associations"][0][
        "department"
    ] = "Unknown Department"

    with pytest.raises(
        ConfigurationIntegrityError,
        match="Unknown department reference",
    ):
        validate_department_references(
            editorial, register
        )


def test_duplicate_department(editorial, register):
    editorial["departments"].append(
        {"name": "Department A"}
    )

    with pytest.raises(
        ConfigurationIntegrityError,
        match="Duplicate department name",
    ):
        validate_department_references(
            editorial, register
        )


@pytest.mark.parametrize("name", ["", None, 42, "   "])
def test_invalid_department_name(
    editorial, register, name
):
    editorial["departments"][0]["name"] = name

    with pytest.raises(
        ConfigurationIntegrityError,
        match="Invalid department name",
    ):
        validate_department_references(
            editorial, register
        )


def test_invalid_department_structure(editorial, register):
    editorial["departments"] = {}

    with pytest.raises(
        ConfigurationIntegrityError,
        match="Departments must be a list",
    ):
        validate_department_references(
            editorial, register
        )


def test_department_without_publications(editorial, register):
    register["department_associations"] = []

    result = validate_department_references(
        editorial, register
    )

    assert result["departments"] == 2
    assert result["associations"] == 0


def test_load_related_documents(
    editorial, register, tmp_path
):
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

    result = validate_configuration_relationships(
        editorial_path,
        publications_path,
    )

    assert result["departments"] == 2
    assert result["publications"] == 1
    assert result["associations"] == 1
