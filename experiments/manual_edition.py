from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from morning_paper.sources import read_feed
from morning_paper.extract import fill
from morning_paper.models import Edition, Section
from morning_paper.epub import build

# Our approved editorial selections
selections = [
    (
        "The Public Domain Review",
        "https://publicdomainreview.org/rss.xml",
        "Licence to Share:"
    ),
    (
        "Aeon",
        "https://aeon.co/feed.rss",
        "The whole of capitalism"
    ),
    (
        "Aeon",
        "https://aeon.co/feed.rss",
        "The roots weaver"
    ),
]

# Retrieve each feed once
feeds = {}
since = datetime.now(timezone.utc) - timedelta(days=90)

articles = []

for publication, feed_url, title in selections:
    print(f"\nLooking for: {title}")

    if feed_url not in feeds:
        feeds[feed_url] = read_feed(feed_url, since)

    article = next(
        (
            item for item in feeds[feed_url]
            if item.title.casefold().startswith(title.casefold())
        ),
        None
    )

    if article is None:
        print("Article not found. Skipping.")
        continue

    article.source = publication
    article.blurb = article.snippet
    article.full = True

    if fill(article, timeout=20, min_words=150):
        articles.append(article)
        print(f"Collected: {article.title}")
        print(f"Words: {article.words}")
    else:
        print("Insufficient text. Skipping.")

if not articles:
    raise SystemExit("No articles collected. Edition cancelled.")

# Assemble our department
department = Section(
    name="The Curious Reader",
    items=articles
)

# Assemble our newspaper
edition = Edition(
    title="The Morning Edition",
    tagline="The Editor's Choice - No. 003",
    date=datetime.now(ZoneInfo("America/Denver")),
    sections=[department]
)

# Send our edition to the printing press
output = Path("test-edition-003.epub")
build(edition, output)

total_words = sum(article.words for article in articles)

print("\n" + "=" * 50)
print("THE MORNING EDITION")
print("Edition 003 is ready!")
print(f"Articles: {len(articles)}")
print(f"Total words: {total_words:,}")
print(f"File: {output}")
print("=" * 50)
