"""Resolve normalized publication configuration for editorial use."""

from copy import deepcopy

from .config_yaml import load_yaml
from .publication_schema import load_register
from .config_integrity import validate_department_references


def resolve_editorial(editorial, register):
    """Return editorial configuration with eligible sources resolved."""

    validate_department_references(editorial, register)

    resolved = deepcopy(editorial)

    publications = register["publications"]

    departments = {
        department["name"]: department
        for department in resolved["departments"]
    }

    # Remove legacy source definitions from the resolved copy.
    for department in departments.values():
        department["sources"] = []

    # Resolve eligible publication relationships.
    for association in register["department_associations"]:

        if not association["enabled"]:
            continue

        publication = publications[
            association["publication_id"]
        ]

        if publication["status"] != "active":
            continue

        department = departments[
            association["department"]
        ]

        for feed in publication["feeds"]:

            if feed["status"] != "active":
                continue

            department["sources"].append({
                "name": publication["name"],
                "feed": feed["url"],
            })

    return resolved


def load_resolved_editorial(
    editorial_path,
    publications_path,
):
    """Load, validate and resolve editorial configuration."""

    editorial = load_yaml(editorial_path)
    register = load_register(publications_path)

    return resolve_editorial(editorial, register)
