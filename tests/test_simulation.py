import copy
import json
from pathlib import Path
import unittest

from backend.services.simulation import simulate_version_change

ROOT = Path(__file__).resolve().parents[1]

class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.inventory = json.loads((ROOT / "data/samples/moodle_php.json").read_text())
        self.rules = json.loads((ROOT / "data/catalogs/compatibility.json").read_text())

    def test_moodle_blocks_php_84_without_changing_inventory(self):
        before = copy.deepcopy(self.inventory)
        result = simulate_version_change(self.inventory, "php-demo", "8.4.0", self.rules)

        self.assertEqual("blocked", result["result"])
        self.assertEqual("moodle-demo", result["blockers"][0]["component_id"])
        self.assertEqual(self.rules[0]["reference"], result["blockers"][0]["reference"])
        self.assertEqual("campus-demo", result["affected_system_ids"][0])
        self.assertEqual({"moodle-demo", "tema-demo"}, {
            item["component_id"] for item in result["related_components"]
        })
        self.assertEqual(before, self.inventory)
        self.assertFalse(result["inventory_modified"])

    def test_supported_branch_still_reports_unknown_indirect_dependency(self):
        result = simulate_version_change(self.inventory, "php-demo", "8.3.10", self.rules)

        self.assertEqual([], result["blockers"])
        self.assertEqual("unknown", result["result"])
        self.assertEqual("tema-demo", result["unknowns"][0]["component_id"])

    def test_supported_branch_with_only_documented_dependency_has_no_known_conflict(self):
        self.inventory["components"] = [
            component for component in self.inventory["components"]
            if component["id"] != "tema-demo"
        ]
        self.inventory["dependencies"] = [self.inventory["dependencies"][0]]
        result = simulate_version_change(self.inventory, "php-demo", "8.3.10", self.rules)

        self.assertEqual("no_known_conflicts", result["result"])
        self.assertEqual([], result["blockers"])
        self.assertEqual([], result["unknowns"])

    def test_direct_dependency_without_rule_is_unknown(self):
        self.inventory["dependencies"].append({
            "id": "tema-usa-php", "source_id": "tema-demo", "target_id": "php-demo"
        })
        result = simulate_version_change(self.inventory, "php-demo", "8.3.10", self.rules)

        self.assertIn("tema-demo", {item["component_id"] for item in result["unknowns"]})

    def test_cycle_does_not_loop_or_duplicate_components(self):
        self.inventory["dependencies"].append({
            "id": "php-usa-tema", "source_id": "php-demo", "target_id": "tema-demo"
        })
        result = simulate_version_change(self.inventory, "php-demo", "8.4.0", self.rules)

        self.assertEqual(2, len(result["related_components"]))

    def test_invalid_reference_is_rejected(self):
        self.inventory["dependencies"].append({
            "id": "bad", "source_id": "missing", "target_id": "php-demo"
        })
        with self.assertRaisesRegex(ValueError, "Referencia"):
            simulate_version_change(self.inventory, "php-demo", "8.4.0", self.rules)

    def test_demo_lms_does_not_assume_theme_or_plugin_compatibility(self):
        inventory = json.loads((ROOT / "data/samples/demo_lms.json").read_text())
        result = simulate_version_change(inventory, "php-demo", "8.0.0", self.rules)
        self.assertEqual([], result["blockers"])
        self.assertEqual("unknown", result["result"])
        self.assertEqual({"edumy-demo", "botones-demo"}, {
            item["component_id"] for item in result["unknowns"]
        })
        botones = next(x for x in result["unknowns"] if x["component_id"] == "botones-demo")
        self.assertIn("2022020801", botones["reason"])
        self.assertIn("marketplace.moodle.com", botones["reference"])

    def test_moodle_upgrade_checks_botones_exact_build(self):
        inventory = json.loads((ROOT / "data/samples/demo_lms.json").read_text())
        result = simulate_version_change(inventory, "moodle-demo", "4.5.0", self.rules)
        self.assertEqual("blocked", result["result"])
        self.assertEqual({"moodle-demo", "php-demo", "botones-demo"},
                         {x["component_id"] for x in result["blockers"]})
        self.assertEqual("edumy-demo", result["unknowns"][0]["component_id"])
        self.assertTrue(any("marketplace.moodle.com" in x["reference"] for x in result["blockers"]))

    def test_new_moodle_branch_checks_platform_and_missing_prerequisites(self):
        inventory = json.loads((ROOT / "data/samples/demo_lms.json").read_text())
        result = simulate_version_change(inventory, "moodle-demo", "5.3.2", self.rules)
        self.assertEqual({"moodle-demo", "mariadb-demo", "php-demo", "botones-demo"},
                         {item["component_id"] for item in result["blockers"]})
        inventory["dependencies"] = [item for item in inventory["dependencies"]
                                     if item["target_id"] != "mariadb-demo"]
        result = simulate_version_change(inventory, "moodle-demo", "5.3.2", self.rules)
        self.assertTrue(any("No hay un componente MariaDB" in item["reason"]
                            for item in result["unknowns"]))

    def test_moodle_400_is_not_assumed_to_support_php_80(self):
        inventory = json.loads((ROOT / "data/samples/demo_lms.json").read_text())
        next(x for x in inventory["components"] if x["id"] == "moodle-demo")["version"] = "4.0.0"
        result = simulate_version_change(inventory, "php-demo", "8.0.0", self.rules)
        self.assertEqual([], result["blockers"])
        self.assertEqual("unknown", result["result"])


if __name__ == "__main__":
    unittest.main()
