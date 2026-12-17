from morning_paper.art_rights import publication_eligible

import io
import json
import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

log = logging.getLogger(__name__)

from .storage import storage_root

ROOT = storage_root()
COLLECTION = ROOT / "assets/covers/acquisitions"


def get_font(size, bold=False):
    names = [
        "DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
        if bold else
        "/System/Library/Fonts/Supplemental/Georgia.ttf"
    ]

    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue

    return ImageFont.load_default(size=size)


def load_eligible_artwork():
    """Load eligible artwork from the permanent collection."""

    registry_path = ROOT / "data/art/registry.json"

    if not registry_path.exists():
        return []

    registry = json.loads(
        registry_path.read_text(encoding="utf-8")
    )

    eligible = []

    for entry in registry:
        image_path = ROOT / entry["image"]
        metadata_path = ROOT / entry["metadata"]

        if not image_path.is_file():
            continue

        if not metadata_path.is_file():
            continue

        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        if not publication_eligible(metadata):
            continue

        eligible.append(
            (entry, image_path, metadata)
        )

    return eligible


def select_artwork(ed):
    """Select artwork according to publication policy."""

    from morning_paper.art_discovery import load_policy
    from morning_paper.art_rotation import publication_mode
    from morning_paper.cover_selection import choose_local_artwork
    from morning_paper.cover_discovery import discover_cover

    policy = load_policy()

    history_path = ROOT / "data/art/publication_history.json"

    history = json.loads(
        history_path.read_text(encoding="utf-8")
    ) if history_path.exists() else {}

    edition_date = ed.date.strftime("%Y-%m-%d")
    mode = publication_mode(edition_date, policy=policy)

    candidates = load_eligible_artwork()

    selected = choose_local_artwork(
        candidates,
        history,
        edition_date,
        mode,
        allow_fallback=False,
    )

    if selected is None and mode == "discovery":
        discover_cover(edition_date, policy)

        candidates = load_eligible_artwork()

        selected = choose_local_artwork(
            candidates,
            history,
            edition_date,
            mode,
            allow_fallback=False,
        )

    if selected is None:
        selected = choose_local_artwork(
            candidates,
            history,
            edition_date,
            mode,
            allow_fallback=policy["publication"].get(
                "fallback_to_existing", False
            ),
        )

    if selected is None:
        raise ValueError("No eligible artwork available")

    entry, image_path, metadata = selected

    log.info(
        "Selected artwork %s for %s (%s)",
        entry["id"],
        edition_date,
        mode,
    )

    return image_path, metadata


def wrap_text(draw, text, font, max_width):

    lines = []
    current = ""

    for word in text.split():
        candidate = f"{current} {word}".strip()

        if current and draw.textlength(
            candidate, font=font
        ) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    return lines


def illustrated_cover(ed, *, selection=None):

    from .art_metadata import normalize_artwork

    image_path, metadata = (
        select_artwork(ed) if selection is None else selection
    )
    art = normalize_artwork(metadata)

    W, H = 1236, 1648
    M = 80

    canvas = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(canvas)

    masthead = get_font(78, bold=True)
    date_font = get_font(34)

    draw.text(
        (W // 2, 100),
        ed.title,
        font=masthead,
        fill=0,
        anchor="mm"
    )

    draw.line((M, 175, W-M, 175), fill=0, width=4)
    draw.line((M, 185, W-M, 185), fill=0, width=2)

    draw.text(
        (W // 2, 230),
        ed.date.strftime("%A, %B %d, %Y"),
        font=date_font,
        fill=0,
        anchor="mm"
    )

    attribution = " | ".join(
        part for part in [
            art["attribution"],
            art["date"]
        ] if part
    )

    institution = art["institution"]

    if art["rights_label"]:
        institution += " | " + art["rights_label"]

    caption = [
        (art["title"], 36, True),
        (attribution, 30, False),
        (art["medium"], 28, False),
        (art["artist_profile"], 28, False),
        (art["context"], 28, False),
        (institution, 26, False)
    ]

    caption_lines = []

    for text, size, bold in caption:

        if not text:
            continue

        font = get_font(size, bold=bold)

        while (
            max(
                draw.textlength(word, font=font)
                for word in text.split()
            ) > W - 2*M
            and size > 20
        ):
            size -= 1
            font = get_font(size, bold=bold)

        for line in wrap_text(
            draw, text, font, W - 2*M
        ):
            caption_lines.append((line, font, size + 12))

    caption_height = sum(
        height for _, _, height in caption_lines
    )

    caption_top = H - 60 - caption_height
    image_top = 290
    image_bottom = caption_top - 35
    image_height = image_bottom - image_top

    if image_height < 400:
        raise ValueError("Artwork caption is too long")

    with Image.open(image_path) as original:

        artwork = ImageOps.exif_transpose(original)
        artwork = artwork.convert("L")

        artwork = ImageOps.contain(
            artwork,
            (W - 2*M, image_height),
            Image.Resampling.LANCZOS
        )

    x = (W - artwork.width) // 2
    y = image_top + (image_height - artwork.height) // 2

    canvas.paste(artwork, (x, y))

    draw.line(
        (M, caption_top-15, W-M, caption_top-15),
        fill=0,
        width=2
    )

    y = caption_top

    for line, font, height in caption_lines:

        draw.text(
            (W // 2, y + height // 2),
            line,
            font=font,
            fill=0,
            anchor="mm"
        )

        y += height

    buffer = io.BytesIO()
    canvas.save(buffer, format="JPEG", quality=90)

    return buffer.getvalue()


def record_publication(ed, art_id):
    history_path = ROOT / "data/art/publication_history.json"

    history = json.loads(
        history_path.read_text(encoding="utf-8")
    )

    edition_date = ed.date.strftime("%Y-%m-%d")

    if history.get(edition_date) == art_id:
        return

    history[edition_date] = art_id

    temporary = history_path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(history, indent=2) + "\n",
        encoding="utf-8"
    )

    temporary.replace(history_path)

    log.info(
        "Recorded artwork %s for %s",
        art_id,
        edition_date
    )
