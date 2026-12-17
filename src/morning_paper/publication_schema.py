"""Validation for the publication authority register."""

import re
from urllib.parse import urlsplit

from datetime import date

from .config_yaml import load_yaml


PUBLICATION_STATUSES = {
    "registered",
    "under_evaluation",
    "active",
    "inactive",
    "excluded",
}

FEED_STATUSES = {"active", "inactive"}


class PublicationSchemaError(ValueError):
    """Raised when a publication register is invalid."""


def require(condition, message):
    if not condition:
        raise PublicationSchemaError(message)


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def valid_identifier(value):
    return (
        isinstance(value, str)
        and re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", value)
        is not None
    )


def valid_url(value):
    if not nonempty_string(value):
        return False

    try:
        parsed = urlsplit(value)

        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and not any(c.isspace() for c in value)
            and parsed.username is None
            and parsed.password is None
        )

    except ValueError:
        return False


def optional_text(value):
    return value is None or nonempty_string(value)


def optional_date(value):
    if value is None:
        return True

    if not isinstance(value, str):
        return False

    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False

    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def validate_administrative_metadata(identifier, record):
    evaluation = record.get("evaluation")

    require(
        isinstance(evaluation, dict),
        f"{identifier}: invalid evaluation metadata",
    )

    require(
        optional_date(evaluation.get("last_checked")),
        f"{identifier}: invalid evaluation date",
    )

    require(
        optional_text(evaluation.get("reason")),
        f"{identifier}: invalid evaluation reason",
    )

    require(
        optional_text(record.get("notes")),
        f"{identifier}: invalid notes",
    )

    exclusion = record.get("exclusion")

    if record["status"] == "excluded":
        require(
            isinstance(exclusion, dict)
            and nonempty_string(exclusion.get("reason")),
            f"{identifier}: exclusion reason required",
        )

        require(
            optional_date(exclusion.get("excluded_at")),
            f"{identifier}: invalid exclusion date",
        )

        require(
            optional_text(exclusion.get("excluded_by")),
            f"{identifier}: invalid exclusion agent",
        )

    else:
        require(
            exclusion is None,
            f"{identifier}: unexpected exclusion metadata",
        )


def validate_register(register):
    require(
        isinstance(register, dict),
        "Register must be a mapping",
    )

    version = register.get("schema_version")

    require(
        type(version) is int and version == 2,
        "Unsupported schema version",
    )

    publications = register.get("publications")

    require(
        isinstance(publications, dict),
        "Publications must be a mapping",
    )

    for identifier, record in publications.items():

        require(
            valid_identifier(identifier),
            f"Invalid publication identifier: {identifier}",
        )

        require(
            isinstance(record, dict),
            f"{identifier}: record must be a mapping",
        )

        require(
            nonempty_string(record.get("name")),
            f"{identifier}: invalid name",
        )

        require(
            valid_url(record.get("website")),
            f"{identifier}: invalid website",
        )

        status = record.get("status")

        require(
            isinstance(status, str)
            and status in PUBLICATION_STATUSES,
            f"{identifier}: invalid status",
        )

        validate_administrative_metadata(
            identifier, record
        )

        feeds = record.get("feeds")

        require(
            isinstance(feeds, list),
            f"{identifier}: feeds must be a list",
        )

        feed_ids = set()
        feed_urls = set()
        active_feeds = 0

        for feed in feeds:

            require(
                isinstance(feed, dict),
                f"{identifier}: invalid feed record",
            )

            feed_id = feed.get("id")
            url = feed.get("url")
            feed_status = feed.get("status")

            require(
                valid_identifier(feed_id),
                f"{identifier}: invalid feed identifier",
            )

            require(
                feed_id not in feed_ids,
                f"{identifier}: duplicate feed identifier",
            )

            require(
                valid_url(url),
                f"{identifier}: invalid feed URL",
            )

            require(
                url not in feed_urls,
                f"{identifier}: duplicate feed URL",
            )

            require(
                isinstance(feed_status, str)
                and feed_status in FEED_STATUSES,
                f"{identifier}: invalid feed status",
            )

            feed_ids.add(feed_id)
            feed_urls.add(url)

            if feed_status == "active":
                active_feeds += 1

        if status == "active":
            require(
                active_feeds > 0,
                f"{identifier}: active publication has no active feeds",
            )

        if status == "excluded":
            exclusion = record.get("exclusion")

            require(
                isinstance(exclusion, dict)
                and nonempty_string(exclusion.get("reason")),
                f"{identifier}: exclusion reason required",
            )

            require(
                active_feeds == 0,
                f"{identifier}: excluded publication has active feeds",
            )

    associations = register.get("department_associations")

    require(
        isinstance(associations, list),
        "Department associations must be a list",
    )

    seen = set()

    for association in associations:

        require(
            isinstance(association, dict),
            "Invalid department association",
        )

        department = association.get("department")
        identifier = association.get("publication_id")
        enabled = association.get("enabled")

        require(
            nonempty_string(department),
            "Invalid department name",
        )

        require(
            valid_identifier(identifier)
            and identifier in publications,
            f"Unknown publication reference: {identifier}",
        )

        require(
            type(enabled) is bool,
            f"{identifier}: enabled must be Boolean",
        )

        pair = (department, identifier)

        require(
            pair not in seen,
            f"Duplicate department association: {pair}",
        )

        seen.add(pair)

        if enabled:
            require(
                publications[identifier]["status"] == "active",
                f"{identifier}: enabled association requires active publication",
            )

    return register


def load_register(path):
    return validate_register(load_yaml(path))
