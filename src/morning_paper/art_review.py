"""Persistent review queue for prospective artwork acquisitions."""

import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from morning_paper.art_rights import normalize_rights

from .storage import storage_root

ROOT = storage_root()
QUEUE = ROOT / "data/art/review_queue"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def save_record(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            delete=False,
        ) as file:
            temporary = Path(file.name)

            json.dump(
                record,
                file,
                indent=2,
                ensure_ascii=False,
            )

        temporary.replace(path)

    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def enqueue_artwork(raw, metadata):
    art_id = (
        f'{metadata["provider"]}_'
        f'{metadata["objectID"]}'
    )

    if not re.fullmatch(r"[A-Za-z0-9_-]+", art_id):
        raise ValueError("Invalid artwork identifier")

    path = QUEUE / f"{art_id}.json"

    if path.exists():
        return path, False

    metadata = dict(metadata)
    metadata["rights"] = normalize_rights(metadata)

    record = {
        "id": art_id,
        "discovered_at": timestamp(),
        "metadata": metadata,
        "source_metadata": raw,
        "collection_status": "pending",
        "reviewed_at": None,
        "reviewed_by": None,
        "review_notes": "",
    }

    save_record(path, record)

    return path, True


def pending_reviews():
    if not QUEUE.exists():
        return []

    records = []

    for path in sorted(QUEUE.glob("*.json")):
        record = json.loads(
            path.read_text(encoding="utf-8")
        )

        if record["collection_status"] == "pending":
            records.append(record)

    return records


def review_artwork(
    art_id,
    *,
    collection_status,
    rights_review,
    reviewed_by,
    notes,
):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", art_id):
        raise ValueError("Invalid artwork identifier")

    if collection_status not in {"accepted", "declined"}:
        raise ValueError("Invalid collection decision")

    if rights_review not in {"approved", "rejected", "pending"}:
        raise ValueError("Invalid rights decision")

    if not reviewed_by.strip() or not notes.strip():
        raise ValueError("Reviewer and rationale are required")

    path = QUEUE / f"{art_id}.json"

    record = json.loads(
        path.read_text(encoding="utf-8")
    )

    if record.get("reviewed_at"):
        history = record.setdefault("review_history", [])

        history.append({
            "collection_status": record["collection_status"],
            "rights": normalize_rights(record["metadata"]),
            "reviewed_at": record["reviewed_at"],
            "reviewed_by": record["reviewed_by"],
            "review_notes": record["review_notes"],
        })

    metadata = record["metadata"]
    rights = normalize_rights(metadata)

    rights["review_status"] = rights_review
    metadata["rights"] = rights
    metadata["rights"] = normalize_rights(metadata)

    record["collection_status"] = collection_status
    record["reviewed_at"] = timestamp()
    record["reviewed_by"] = reviewed_by
    record["review_notes"] = notes

    save_record(path, record)

    return record


def acquisition_eligible(record):
    """Require both collection acceptance and rights eligibility."""

    if record.get("collection_status") != "accepted":
        return False

    metadata = record.get("metadata", {})

    return normalize_rights(metadata)[
        "eligible_for_publication"
    ]


def get_review(art_id):
    """Retrieve an existing artwork review record."""

    if not re.fullmatch(r"[A-Za-z0-9_-]+", art_id):
        raise ValueError("Invalid artwork identifier")

    path = QUEUE / f"{art_id}.json"

    if not path.exists():
        return None

    record = json.loads(
        path.read_text(encoding="utf-8")
    )

    if record.get("id") != art_id:
        raise ValueError("Review identifier mismatch")

    return record
