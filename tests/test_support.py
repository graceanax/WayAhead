import json
from datetime import date
from pathlib import Path
import unittest

from backend.services.support import evaluate_support


ROOT = Path(__file__).resolve().parents[1]


class SupportTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / "data/catalogs/php_support.json").read_text())

    def test_php_82_is_near_end_but_still_receives_security_fixes(self):
        finding = evaluate_support("php", "8.2.36", self.catalog, date(2026, 12, 12))

        self.assertEqual("near_end", finding["status"])
        self.assertEqual("security_only", finding["phase"])
        self.assertEqual("2026-12-31", finding["security_until"])
        self.assertEqual("snapshot", finding["source"]["kind"])

    def test_status_changes_after_security_support_ends(self):
        finding = evaluate_support("php", "8.2.36", self.catalog, date(2027, 1, 1))

        self.assertEqual("ended", finding["status"])

    def test_unknown_branch_is_not_called_supported(self):
        finding = evaluate_support("php", "9.0.0", self.catalog, date(2026, 12, 12))

        self.assertEqual("unknown", finding["status"])

    def test_corrupt_dates_are_rejected(self):
        self.catalog["products"][0]["releases"][0]["security_until"] = "invalid"

        with self.assertRaisesRegex(ValueError, "Fechas"):
            evaluate_support("php", "8.2.36", self.catalog, date(2026, 12, 12))


if __name__ == "__main__":
    unittest.main()
