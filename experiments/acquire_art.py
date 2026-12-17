"""Acquire selected Met artworks using the shared engine."""

import time

from morning_paper.museums.met import (
    fetch_artwork,
    adapt_artwork,
)

from morning_paper.acquisition import acquire_artwork


OBJECT_IDS = [
    56995,
    57342,
    460057,
    392241,
    392242,
]


def main():
    for object_id in OBJECT_IDS:
        try:
            raw = fetch_artwork(object_id)
            metadata = adapt_artwork(raw)

            folder = acquire_artwork(
                "met",
                raw,
                metadata,
            )

            print(f"Collection location: {folder}")

        except Exception as error:
            print(f"Failed {object_id}: {error}")

        finally:
            time.sleep(1)


if __name__ == "__main__":
    main()
