from pathlib import Path
from math import ceil

import yaml

ROOT = Path(__file__).resolve().parents[2]


class ReadingBudget:

    def __init__(self, edition_date):
        config = yaml.safe_load(
            (ROOT / "editorial.yml").read_text(
                encoding="utf-8"
            )
        )

        policy = config["reading_budget"]

        self.words_per_minute = policy["words_per_minute"]

        day = edition_date.strftime("%a").lower()

        self.minutes = policy["daily_minutes"][day]

        self.max_words = (
            self.minutes * self.words_per_minute
        )

        self.used_words = 0

    @property
    def remaining_words(self):
        return self.max_words - self.used_words

    @property
    def used_minutes(self):
        return self.used_words / self.words_per_minute

    @property
    def remaining_minutes(self):
        return self.remaining_words / self.words_per_minute

    def estimate_minutes(self, words):
        return ceil(words / self.words_per_minute)

    def can_fit(self, words):
        return 0 <= words <= self.remaining_words

    def add(self, words):
        if not self.can_fit(words):
            return False

        self.used_words += words
        return True

    def summary(self):
        return (
            f"Reading time: {self.used_minutes:.1f} "
            f"/ {self.minutes} minutes\n"
            f"Remaining: {self.remaining_minutes:.1f} minutes\n"
            f"Words: {self.used_words:,} "
            f"/ {self.max_words:,}"
        )
