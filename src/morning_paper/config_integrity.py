"""Cross-document configuration integrity constraints."""

from .config_yaml import load_yaml
from .publication_schema import (
    load_register,
    validate_register,
    nonempty_string,
)


class ConfigurationIntegrityError(ValueError):
    """Raised when configuration relationships are invalid."""


def validate_department_references(editorial, register):
    """Validate publication relationships against editorial departments."""

    validate_register(register)

    if not isinstance(editorial, dict):
        raise ConfigurationIntegrityError(
            "Editorial configuration must be a mapping"
        )

    departments = editorial.get("departments")

    if not isinstance(departments, list):
        raise ConfigurationIntegrityError(
            "Departments must be a list"
        )

    department_names = set()

    for department in departments:

        if not isinstance(department, dict):
            raise ConfigurationIntegrityError(
                "Invalid department record"
            )

        name = department.get("name")

        if not nonempty_string(name):
            raise ConfigurationIntegrityError(
                "Invalid department name"
            )

        if name in department_names:
            raise ConfigurationIntegrityError(
                f"Duplicate department name: {name}"
            )

        department_names.add(name)

    for association in register["department_associations"]:
        name = association["department"]

        if name not in department_names:
            raise ConfigurationIntegrityError(
                f"Unknown department reference: {name}"
            )

    return {
        "departments": len(department_names),
        "publications": len(register["publications"]),
        "associations": len(
            register["department_associations"]
        ),
        "enabled_associations": sum(
            association["enabled"]
            for association in register[
                "department_associations"
            ]
        ),
    }


def validate_configuration_relationships(
    editorial_path,
    publications_path,
):
    """Load and validate related configuration documents."""

    editorial = load_yaml(editorial_path)
    register = load_register(publications_path)

    return validate_department_references(
        editorial,
        register,
    )
