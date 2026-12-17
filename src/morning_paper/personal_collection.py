"""Manage personal artwork collection membership."""

import json
import re
import tempfile

from datetime import datetime, timezone
from pathlib import Path

from morning_paper.art_rights import publication_eligible

from .storage import storage_root

ROOT = storage_root()
COLLECTION = ROOT / "assets/covers/acquisitions"


def set_membership(art_id, *, selected):
    """Update personal collection membership."""

    if not isinstance(art_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]+", art_id
    ):
        raise ValueError("Invalid artwork identifier")

    if not isinstance(selected, bool):
        raise ValueError("Membership must be a Boolean")

    folder = COLLECTION / art_id
    path = folder / "metadata.json"

    if not path.is_file():
        raise FileNotFoundError("Artwork not acquired")

    metadata = json.loads(
        path.read_text(encoding="utf-8")
    )

    if selected:
        if not publication_eligible(metadata):
            raise ValueError("Artwork rights not approved")

        if not (folder / "original.jpg").is_file():
            raise FileNotFoundError("Artwork image missing")

        metadata["personal_selected_at"] = (
            metadata.get("personal_selected_at")
            or datetime.now(timezone.utc).isoformat()
        )
    else:
        metadata["personal_selected_at"] = None

    metadata["personal_collection"] = selected

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=folder,
            delete=False,
        ) as file:
            temporary = Path(file.name)

            json.dump(
                metadata,
                file,
                indent=2,
                ensure_ascii=False,
            )

            file.write("\n")

        temporary.replace(path)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    return metadata
