"""Tests for publication investigation planning."""

from copy import deepcopy

import pytest

from morning_paper.source_investigation import (
    plan_investigations,
)

from morning_paper.publication_schema import (
    PublicationSchemaError,
)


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
            },
            {
                "department": "Department B",
                "publication_id": "example",
                "enabled": False,
            },
        ],
    }


def test_inactive_publication_included(register):
    jobs = plan_investigations(register)

    assert len(jobs) == 1
    assert jobs[0]["publication_id"] == "example"


@pytest.mark.parametrize(
    "status",
    ["registered", "under_evaluation", "active"],
)
def test_eligible_lifecycle_states(register, status):
    record = register["publications"]["example"]
    record["status"] = status

    if status == "active":
        record["feeds"] = [{
            "id": "main",
            "url": "https://example.org/feed",
            "status": "active",
        }]

    assert len(plan_investigations(register)) == 1


def test_excluded_publication_omitted(register):
    record = register["publications"]["example"]

    record["status"] = "excluded"
    record["exclusion"] = {
        "reason": "User preference",
    }

    assert plan_investigations(register) == []


def test_shared_publication_deduplicated(register):
    jobs = plan_investigations(register)

    assert len(jobs) == 1

    assert jobs[0]["departments"] == [
        "Department A",
        "Department B",
    ]


def test_department_filter(register):
    jobs = plan_investigations(
        register,
        departments=["Department B"],
    )

    assert len(jobs) == 1
    assert jobs[0]["departments"] == ["Department B"]


def test_multiple_department_filter(register):
    jobs = plan_investigations(
        register,
        departments=["Department A", "Department B"],
    )

    assert len(jobs) == 1
    assert len(jobs[0]["departments"]) == 2


def test_unknown_department_returns_no_jobs(register):
    assert plan_investigations(
        register,
        departments=["Unknown Department"],
    ) == []


def test_job_metadata_preserved(register):
    job = plan_investigations(register)[0]

    assert job["name"] == "Example Publication"
    assert job["website"] == "https://example.org"


def test_register_not_modified(register):
    original = deepcopy(register)

    plan_investigations(register)

    assert register == original


def test_deterministic_planning(register):
    assert plan_investigations(register) == (
        plan_investigations(register)
    )


def test_invalid_register_rejected(register):
    register["schema_version"] = 99

    with pytest.raises(PublicationSchemaError):
        plan_investigations(register)
