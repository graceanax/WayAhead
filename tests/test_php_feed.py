import copy
from datetime import date
import json
import unittest

from backend.handlers.refresh_support import refresh
from backend.services.php_feed import FEED_URL, normalize_php_feed


FEED = {
    "schema_version": "1.2.1",
    "result": {
        "name": "php",
        "links": {"releasePolicy": "https://www.php.net/supported-versions.php"},
        "releases": [
            {"name": "8.2", "eoasFrom": "2024-12-31", "eolFrom": "2026-12-31"},
            {"name": "8.3", "eoasFrom": "2025-12-31", "eolFrom": "2027-12-31"},
        ],
    },
}


class FakeTable:
    def __init__(self):
        self.writes = []

    def put_item(self, **kwargs):
        self.writes.append(kwargs)


class PhpFeedTests(unittest.TestCase):
    def test_valid_feed_is_reduced_to_support_dates(self):
        catalog = normalize_php_feed(FEED, date(2026, 12, 13))
        product = catalog["products"][0]
        self.assertEqual(FEED_URL, product["source_url"])
        self.assertEqual("2026-12-13", product["consulted_on"])
        self.assertEqual(2, len(product["releases"]))
        self.assertNotIn("latest", product["releases"][0])

    def test_wrong_product_and_bad_dates_do_not_write(self):
        table = FakeTable()
        wrong = copy.deepcopy(FEED)
        wrong["result"]["name"] = "other"
        with self.assertRaises(ValueError):
            refresh(table, "test-table", lambda: wrong, date(2026, 12, 13))
        bad = copy.deepcopy(FEED)
        bad["result"]["releases"][0]["eolFrom"] = "2023-01-01"
        with self.assertRaises(ValueError):
            refresh(table, "test-table", lambda: bad, date(2026, 12, 13))
        self.assertEqual([], table.writes)

    def test_refresh_writes_only_shared_catalog(self):
        table = FakeTable()
        result = refresh(table, "test-table", lambda: FEED, date(2026, 12, 13))
        self.assertEqual(2, result["release_count"])
        item = table.writes[0]["Item"]
        self.assertEqual("CATALOG#SUPPORT", item["PK"]["S"])
        self.assertEqual("PHP", item["SK"]["S"])
        self.assertEqual("external_snapshot", json.loads(item["payload"]["S"])["products"][0]["source_kind"])


if __name__ == "__main__":
    unittest.main()
