"""Normalize artwork rights and determine publication eligibility."""

RIGHTS_STATUSES = {
    "public_domain",
    "cc0",
    "no_known_restrictions",
    "restricted",
    "unknown",
}


def normalize_rights(metadata):
    source = (
        metadata.get("institution")
        or metadata.get("repository")
        or "Unknown institution"
    )

    existing = metadata.get("rights")

    if isinstance(existing, dict):
        status = existing.get("status", "unknown")
        statement = existing.get("statement", "")
        source = existing.get("source") or source
        review = existing.get("review_status", "pending")

    elif "rights" in metadata:
        status = "unknown"
        statement = ""
        review = "pending"

    elif metadata.get("isPublicDomain") is True:
        if metadata.get("provider") == "cleveland":
            status = "cc0"
            statement = "CC0"
        else:
            status = "public_domain"
            statement = "Public domain"

        review = "not_required"

    else:
        status = "unknown"
        statement = ""
        review = "pending"

    if not isinstance(status, str) or status not in RIGHTS_STATUSES:
        status = "unknown"

    if not isinstance(review, str) or review not in {
        "pending", "approved", "rejected", "not_required"
    }:
        review = "pending"

    eligible = False

    if review in {"approved", "not_required"}:
        if status in {"public_domain", "cc0"}:
            eligible = True

        elif status == "no_known_restrictions":
            eligible = review == "approved"

    return {
        "status": status,
        "statement": statement,
        "source": source,
        "review_status": review,
        "eligible_for_publication": eligible,
    }


def publication_eligible(metadata):
    return normalize_rights(metadata)[
        "eligible_for_publication"
    ]


RIGHTS_LABELS = {
    "public_domain": "Public Domain",
    "cc0": "CC0",
    "no_known_restrictions": "No Known Restrictions on Publication",
    "restricted": "Restricted",
    "unknown": "Rights Unknown",
}


def rights_label(metadata):
    status = normalize_rights(metadata)["status"]
    return RIGHTS_LABELS[status]
