import copy
import json
from datetime import date
from pathlib import Path
import unittest
from unittest.mock import patch

from backend.services.simulation import add_scope, simulate_version_change
from backend.services.wordpress_plugin import normalize_core_release, review_wordpress, wordpress_catalog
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

    def test_core_uses_stable_upgrade_offer(self):
        release = normalize_core_release({"offers": [
            {"response": "autoupdate", "current": "7.1.5"},
            {"response": "upgrade", "current": "7.2", "php_version": "7.4"},
        ]}, date(2026, 12, 13))
        self.assertEqual("7.2", release["version"])
        with self.assertRaises(ValueError):
            normalize_core_release({"offers": [{"response": "upgrade", "current": "7.3-beta"}]},
                                   date(2026, 12, 13))

    def test_partial_catalog_keeps_available_sources(self):
        def fixture(slug):
            if slug == "elementor":
                raise OSError("unavailable")
            return {"slug": slug}
        with patch("backend.services.wordpress_plugin._release", side_effect=fixture):
            self.assertEqual(["wordpress", "woocommerce", "wordfence", "wp-mail-smtp"],
                             [r["slug"] for r in wordpress_catalog()["releases"]])

    def test_plugin_tested_version_is_a_warning_and_php_minimum_is_a_blocker(self):
        target = next(c for c in self.inventory["components"] if c["id"] == "wordpress-shop")
        woo = normalize_plugin_release({"slug": "woocommerce", "version": "11.3.2",
            "requires": "7.0", "tested": "7.1.5", "requires_php": "7.4"}, date(2026, 12, 13), "woocommerce")
        core = normalize_core_release({"offers": [{"response": "upgrade", "current": "7.2",
            "php_version": "7.4"}]}, date(2026, 12, 13))
        with patch("backend.services.wordpress_plugin.wordpress_catalog", return_value={"releases": [core, woo]}):
            result = simulate_version_change(self.inventory, target["id"], "7.2", [])
            review_wordpress(result, self.inventory, target, [])
            self.assertEqual("unknown", result["result"])
            self.assertTrue(any("pruebas hasta WordPress 7.1.5" in u["reason"] for u in result["unknowns"]))
            self.assertTrue(any(row["status"] == "unknown" and row["name"] == "Elementor" for row in result["compatibility"]))
            result = simulate_version_change(self.inventory, target["id"], "7.2", [])
            review_wordpress(result, self.inventory, target, [{"component_id": "php-shop", "target_version": "7.3"}])
            self.assertEqual("blocked", result["result"])
            self.assertTrue(any("WooCommerce" in b["reason"] for b in result["blockers"]))

    def test_archive_and_new_release_have_different_coverage(self):
        target = next(c for c in self.inventory["components"] if c["id"] == "wordpress-shop")
        with patch("backend.services.wordpress_plugin.wordpress_catalog", return_value={"releases": [self.release]}):
            for drafts, expected in [([], "untested"), ([{"component_id": "smtp-shop", "target_version": "4.11.0"}], "pass")]:
                result = simulate_version_change(self.inventory, target["id"], "7.2", [])
                review_wordpress(result, self.inventory, target, drafts)
                row = next(r for r in result["compatibility"] if r["component_id"] == "smtp-shop")
                self.assertEqual(expected, row["status"])
                if not drafts:
                    self.assertIn("4.11.0", row["action"])
                    self.assertIn("4.10.0", row["reference"])

if __name__ == "__main__":
    unittest.main()
