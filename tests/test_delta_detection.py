import sys
import unittest

from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT / "src"),
)

from optibot_ai.daily_ingestion import classify_article


class DeltaDetectionTests(unittest.TestCase):

    def test_new_article(self):

        current = {
            "id": "101",
            "sha256": "new_hash",
        }

        result = classify_article(
            None,
            current,
        )

        self.assertEqual(
            result,
            "added",
        )

    def test_updated_article(self):

        previous = {
            "sha256": "old_hash",
            "file_ids": ["file_123"],
        }

        current = {
            "id": "101",
            "sha256": "new_hash",
        }

        result = classify_article(
            previous,
            current,
        )

        self.assertEqual(
            result,
            "updated",
        )

    def test_unchanged_article(self):

        previous = {
            "sha256": "same_hash",
            "file_ids": ["file_123"],
        }

        current = {
            "id": "101",
            "sha256": "same_hash",
        }

        result = classify_article(
            previous,
            current,
        )

        self.assertEqual(
            result,
            "skipped",
        )

    def test_daily_counts(self):

        # Previous run: 30 articles.

        previous = {
            str(i): {
                "sha256": f"hash_{i}",
                "file_ids": [f"file_{i}"],
            }
            for i in range(1, 31)
        }

        current = []

        # Article 1 changed.

        for i in range(1, 31):

            current.append({
                "id": str(i),
                "sha256": (
                    "changed_hash"
                    if i == 1
                    else f"hash_{i}"
                ),
            })

        # Two new articles.

        current.extend([
            {
                "id": "31",
                "sha256": "new_hash_31",
            },
            {
                "id": "32",
                "sha256": "new_hash_32",
            },
        ])

        results = Counter(
            classify_article(
                previous.get(article["id"]),
                article,
            )
            for article in current
        )

        self.assertEqual(results["added"], 2)
        self.assertEqual(results["updated"], 1)
        self.assertEqual(results["skipped"], 29)

        self.assertEqual(
            sum(results.values()),
            32,
        )


if __name__ == "__main__":
    unittest.main()