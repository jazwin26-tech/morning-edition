"""Shared storage locations for The Morning Edition."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def storage_root() -> Path:
    """Return the configured persistent storage root."""

    configured = os.environ.get(
        "MORNING_EDITION_STORAGE"
    )

    if configured:
        return Path(configured).expanduser().resolve()

    return PROJECT_ROOT


def storage_path(relative_path: str) -> Path:
    """Resolve a path within persistent storage."""

    return storage_root() / relative_path


def edition_directory() -> Path:
    """Return the publication output directory."""

    if os.environ.get("MORNING_EDITION_STORAGE"):
        return storage_path("editions")

    return PROJECT_ROOT
