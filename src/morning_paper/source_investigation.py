"""Plan publication investigations from the authority register."""

from .publication_schema import validate_register


def plan_investigations(register, departments=None):
    """Return eligible publication investigation jobs."""

    validate_register(register)

    requested = set(departments or [])
    publications = register["publications"]

    jobs = {}

    for association in register["department_associations"]:

        department = association["department"]

        if requested and department not in requested:
            continue

        identifier = association["publication_id"]
        publication = publications[identifier]

        if publication["status"] == "excluded":
            continue

        if identifier not in jobs:
            jobs[identifier] = {
                "publication_id": identifier,
                "name": publication["name"],
                "website": publication["website"],
                "departments": [],
            }

        jobs[identifier]["departments"].append(department)

    return list(jobs.values())
