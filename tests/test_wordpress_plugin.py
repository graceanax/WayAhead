import copy
import json
from datetime import date
from pathlib import Path
import unittest

from backend.services.simulation import add_scope
from backend.services.wordpress_plugin import assess_smtp_update, normalize_plugin_release

ROOT = Path(__file__).resolve().parents[1]

class WordPressPluginTests(unittest.TestCase):
    def setUp(self):
        self.inventory = json.loads((ROOT / "data/samples/demo_infra.json").read_text())
        self.smtp = next(item for item in self.inventory["components"] if item["id"] == "smtp-shop")
        self.release = normalize_plugin_release({
            "slug": "wp-mail-smtp", "version": "4.11.0", "requires": "5.5",
            "tested": "7.2", "requires_php": "7.4",
        }, date(2026, 12, 13))

    def test_update_has_no_known_blockers_and_stays_on_its_server(self):
        before = copy.deepcopy(self.inventory)
        result = assess_smtp_update(self.inventory, self.smtp, "4.11.0", self.release)
        add_scope(result, self.inventory, self.smtp["id"])
        self.assertEqual("no_known_conflicts", result["result"])
        self.assertEqual(["shop-demo"], result["affected_system_ids"])
        self.assertEqual("demo-tienda", result["scope"]["server_alias"])
        self.assertTrue(any("Respaldar" in step["detail"] for step in result["actions"]))
        self.assertEqual(before, self.inventory)

    def test_other_application_on_same_server_does_not_supply_missing_php(self):
        self.inventory["systems"].append({"id": "blog-demo", "alias": "Blog", "server_id": "server-shop"})
        next(item for item in self.inventory["components"] if item["id"] == "php-shop")["system_ids"] = ["blog-demo"]
        result = assess_smtp_update(self.inventory, self.smtp, "4.11.0", self.release)
        self.assertEqual("unknown", result["result"])
        self.assertTrue(any("Falta PHP" in item["reason"] for item in result["unknowns"]))

    def test_wrong_slug_or_target_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_plugin_release({"slug": "other", "version": "4.11.0",
                                      "requires": "5.5", "tested": "7.2", "requires_php": "7.4"},
                                     date(2026, 12, 13))
        with self.assertRaises(ValueError):
            assess_smtp_update(self.inventory, self.smtp, "9.9.9", self.release)

if __name__ == "__main__":
    unittest.main()
