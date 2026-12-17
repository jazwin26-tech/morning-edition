import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

from morning_paper.models import Item, Section, Edition
from morning_paper.extract import fill
from morning_paper.epub import build

from morning_paper.storage import storage_path



import argparse
from morning_paper.config_yaml import load_yaml
from morning_paper.storage import PROJECT_ROOT
from morning_paper.persistence import write_json


def manual_approve(article):
    return input(
        "Article checked for completeness and permitted use? [y/n]: "
    ).lower() == "y"


def publish_edition(*, approve_article=manual_approve):
    config = load_yaml(PROJECT_ROOT / "editorial.yml")
    DATA = storage_path("data/editorial")
    SELECTIONS = DATA / "selections.json"
    HISTORY = DATA / "history.json"

    if not SELECTIONS.exists():
        raise SystemExit("No selections. Run editorial_desk.py first.")

    selected = json.loads(SELECTIONS.read_text())

    if not selected:
        raise SystemExit("No articles selected.")

    now = datetime.now(ZoneInfo(config["newspaper"]["timezone"]))

    if selected[0].get("edition_date"):
        now = datetime.strptime(
            selected[0]["edition_date"], "%Y-%m-%d"
        ).replace(tzinfo=ZoneInfo(config["newspaper"]["timezone"]))


    from morning_paper.reading_budget import ReadingBudget

    budget = ReadingBudget(now)

    print("\nTODAY'S READING BUDGET")
    print(budget.summary())

    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []

    departments = {}
    published = []

    for record in selected:
        department = record["department"]

        article = Item(
            id=record["id"],
            url=record["url"],
            title=record["title"],
            source=record["source"],
            author=record["author"],
            snippet=record["snippet"],
            feed_html=record["feed_html"],
            blurb=record["snippet"],
            full=True
        )

        print(f"\nPreparing: {article.title}")

        if not fill(article, timeout=20, min_words=150):
            print("Insufficient text. Skipping.")
            continue

        print(f"Extracted {article.words:,} words.")
        print(
            f"Estimated reading time: "
            f"{budget.estimate_minutes(article.words)} minutes"
        )

        if not budget.can_fit(article.words):
            print("Exceeds remaining reading budget. Skipping.")
            continue

        print(
            f"Remaining allowance: "
            f"{budget.remaining_minutes:.1f} minutes"
        )

        print(article.url)

        if not approve_article(article):
            print("Article skipped.")
            continue

        budget.add(article.words)

        print(budget.summary())

        departments.setdefault(department, []).append(article)
        published.append(article.url)

    if not published:
        raise SystemExit("No approved articles. Publication cancelled.")


    sections = [
        Section(name=name, items=articles)
        for name, articles in departments.items()
    ]

    edition = Edition(
        title=config["newspaper"]["title"],
        tagline="Your daily collection of curiosities",
        date=now,
        sections=sections
    )

    from morning_paper.storage import edition_directory

    edition_directory().mkdir(parents=True, exist_ok=True)
    output = edition_directory() / f"Morning-Edition-{now:%Y-%m-%d}.epub"

    from morning_paper.artwork import record_publication

    featured = []

    build(edition, output, featured_artwork=featured)

    if featured:
        record_publication(edition, featured[0])
        print(f"Featured artwork: {featured[0]}")
    else:
        print("Original newspaper cover used.")

    history = list(dict.fromkeys(history + published))
    write_json(HISTORY, history)

    words = sum(
        article.words
        for section in sections
        for article in section.items
    )

    print("\n" + "=" * 50)
    print("THE MORNING EDITION")
    print("Ready for publication!")
    print(f"Departments: {len(sections)}")
    print(f"Articles: {len(published)}")
    print(f"Words: {words:,}")
    print(f"Estimated reading time: {budget.used_minutes:.1f} minutes")
    print(f"Reading allowance: {budget.minutes} minutes")

    print(f"File: {output}")
    print("=" * 50)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.parse_args(argv)
    publish_edition()


if __name__ == "__main__":
    main()
