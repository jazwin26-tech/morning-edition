import json
import argparse
import re
import html
import yaml

from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from morning_paper.sources import read_feed

parser = argparse.ArgumentParser()
parser.add_argument("--date")
args = parser.parse_args()

config = yaml.safe_load(
    Path("editorial.yml").read_text()
)

zone = ZoneInfo(config["newspaper"]["timezone"])

now = datetime.now(zone)

edition_date = (
    datetime.strptime(args.date, "%Y-%m-%d").date()
    if args.date else now.date()
)

day = edition_date.strftime("%a").lower()

DATA = Path("data/editorial")
DATA.mkdir(parents=True, exist_ok=True)

HISTORY = DATA / "history.json"
SELECTIONS = DATA / "selections.json"

history = (
    json.loads(HISTORY.read_text())
    if HISTORY.exists() else []
)

seen = set(history)
selected = []
feed_cache = {}

# Preliminary editorial screening
exclude = re.compile(
    r"\b("
    r"sponsored|giveaway|fundraiser|"
    r"deals of the day|gift guide|"
    r"murder|shooting|suicide|"
    r"lynching|slain|wrongful death|"
    r"sexual assault|obituary"
    r")\b",
    re.IGNORECASE
)

def eligible(article):
    if not article.title.strip():
        return False

    if "/videos/" in article.url:
        return False

    if exclude.search(
        article.title + " " + article.snippet
    ):
        return False

    return True

print("\nTHE MORNING EDITION")
print(edition_date.strftime("%A, %B %d, %Y"))
print("=" * 60)

for department in config["departments"]:

    if day not in department["days"]:
        continue

    name = department["name"]

    print(f"\n{name.upper()}")
    print("=" * 60)

    candidates = []
    local_seen = set()

    for source in department["sources"]:

        url = source["feed"]

        try:
            if url not in feed_cache:
                feed_cache[url] = read_feed(
                    url,
                    datetime.now(timezone.utc)
                    - timedelta(days=14)
                )

            count = 0

            for article in feed_cache[url]:

                if article.url in seen:
                    continue

                if article.url in local_seen:
                    continue

                if not eligible(article):
                    continue

                local_seen.add(article.url)

                candidates.append(
                    (article, source["name"])
                )

                count += 1

                if count >= 3:
                    break

        except Exception as error:
            print(
                f"{source['name']} unavailable: {error}"
            )

    if not candidates:
        print("No suitable candidates.")
        continue

    for number, (article, publication) in enumerate(
        candidates, start=1
    ):
        print(f"\n[{number}] {html.unescape(article.title)}")
        print(f"    {publication}")
        print(f"    {html.unescape(article.snippet)}")
        print("-" * 50)

    while True:
        choice = input(
            "\nSelect numbers, or Enter to skip: "
        ).strip()

        if not choice:
            break

        try:
            numbers = list(dict.fromkeys(
                int(n.strip())
                for n in choice.split(",")
            ))

            if not all(
                1 <= n <= len(candidates)
                for n in numbers
            ):
                raise ValueError

        except ValueError:
            print("Please enter valid article numbers.")
            continue

        for number in numbers:

            article, publication = candidates[number - 1]

            selected.append({
                "id": article.id,
                "url": article.url,
                "title": html.unescape(article.title),
                "source": publication,
                "author": article.author,
                "snippet": html.unescape(article.snippet),
                "feed_html": article.feed_html,
                "department": name,
                "edition_date": edition_date.isoformat()
            })

            seen.add(article.url)

        break

print("\nYOUR EDITORIAL SELECTIONS")
print("=" * 60)

for article in selected:
    print(f"{article['department']}: {article['title']}")

print(f"\nTotal selected: {len(selected)}")

if not selected:
    raise SystemExit("No articles selected.")

if input("Approve selections? [y/n]: ").lower() == "y":

    SELECTIONS.write_text(
        json.dumps(
            selected,
            indent=2,
            ensure_ascii=False
        )
    )

    print("Selections saved. Ready for publication.")

else:
    print("Selections not saved.")
