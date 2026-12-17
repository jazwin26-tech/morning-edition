import json
import argparse
from pathlib import Path
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor

import requests
import feedparser
from lxml import html

from morning_paper.extract import fetch_article
from morning_paper.text import word_count
from morning_paper.publication_schema import load_register
from morning_paper.source_investigation import plan_investigations

KNOWN_FEEDS = {
    "JSTOR Daily": "https://daily.jstor.org/feed/",
    "Aeon": "https://aeon.co/feed.rss",
    "The Public Domain Review":
        "https://publicdomainreview.org/rss.xml",
    "Psyche": "https://psyche.co/feed.rss",
}

HEADERS = {
    "User-Agent": "MorningEdition/0.1 Personal RSS Reader"
}

def investigate(name, website):
    result = {
        "publication": str(name),
        "website": website,
        "status": "needs_review",
        "feed": None,
        "entries": 0,
        "samples": [],
    }

    possible_feeds = []

    if name in KNOWN_FEEDS:
        possible_feeds.append(KNOWN_FEEDS[name])

    try:
        response = requests.get(
            website, headers=HEADERS, timeout=10
        )
        response.raise_for_status()

        document = html.fromstring(response.content)

        for link in document.xpath("//link[@href]"):
            kind = link.get("type", "")

            if kind in (
                "application/rss+xml",
                "application/atom+xml"
            ):
                possible_feeds.append(
                    urljoin(response.url, link.get("href"))
                )

    except Exception as error:
        result["website_error"] = str(error)

    for suffix in (
        "feed/", "rss", "rss.xml", "feed.xml", "atom.xml"
    ):
        possible_feeds.append(
            urljoin(website.rstrip("/") + "/", suffix)
        )

    for feed_url in dict.fromkeys(possible_feeds):
        try:
            response = requests.get(
                feed_url, headers=HEADERS, timeout=8
            )
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            if not feed.version or not feed.entries:
                continue

            result["feed"] = feed_url
            result["entries"] = len(feed.entries)
            result["status"] = "feed_found"

            entries = [
                entry for entry in feed.entries
                if entry.get("link")
            ]

            for entry in entries[:2]:
                sample = {
                    "title": entry.get("title", ""),
                    "url": entry.link,
                    "words": 0,
                }

                try:
                    body = fetch_article(
                        entry.link, timeout=15
                    )
                    sample["words"] = word_count(body)

                except Exception as error:
                    sample["error"] = str(error)

                result["samples"].append(sample)

            if any(
                s["words"] >= 150
                for s in result["samples"]
            ):
                result["status"] = "text_found"

            return result

        except Exception:
            continue

    return result




from morning_paper.storage import PROJECT_ROOT
from morning_paper.persistence import write_json


def investigate_sources(departments=None):
    registry = load_register(
        PROJECT_ROOT / "publications.yml"
    )

    jobs = plan_investigations(
        registry,
        departments=departments,
    )

    if not jobs:
        raise SystemExit("No matching publications.")

    print(f"\nInvestigating {len(jobs)} publications...")
    print("=" * 60)

    results = []

    def run_job(job):
        result = investigate(job["name"], job["website"])
        result["publication_id"] = job["publication_id"]
        result["departments"] = job["departments"]
        return result

    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(run_job, jobs):
            results.append(result)

            print(
                f"\n[{result['status']}] "
                f"{result['publication']}"
            )

            if result["feed"]:
                print(f"  Feed: {result['feed']}")
                print(f"  Entries: {result['entries']}")

            for sample in result["samples"]:
                print(
                    f"  {sample['words']:,} words | "
                    f"{sample['title']}"
                )

    from morning_paper.storage import storage_path

    output = storage_path("data/editorial/source_report.json")
    output.parent.mkdir(parents=True, exist_ok=True)

    write_json(output, results)

    print("\n" + "=" * 60)
    print("SOURCE INVESTIGATION COMPLETE")

    for status in (
        "text_found", "feed_found", "needs_review"
    ):
        count = sum(
            r["status"] == status for r in results
        )
        print(f"{status}: {count}")

    print(f"Report: {output}")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--department", action="append")
    args = parser.parse_args(argv)
    investigate_sources(args.department)


if __name__ == "__main__":
    main()
