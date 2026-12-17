"""Atomic JSON persistence."""

import json
import tempfile
from pathlib import Path


def write_json(path, value):
    path = Path(path)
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
                value, file,
                indent=2,
                ensure_ascii=False,
            )

        temporary.replace(path)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
