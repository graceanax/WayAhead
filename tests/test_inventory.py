import copy
import json
from pathlib import Path
import unittest

from backend.services.inventory import normalize_initial_inventory


ROOT = Path(__file__).resolve().parents[1]


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "data/samples/moodle_php.json").read_text())

    def test_valid_import_replaces_local_ids_and_keeps_references(self):
        original = copy.deepcopy(self.data)
        normalized = normalize_initial_inventory(self.data)

        self.assertEqual(original, self.data)
        self.assertNotEqual("php-demo", normalized["components"][1]["id"])
        self.assertEqual(normalized["servers"][0]["id"], normalized["systems"][0]["server_id"])
        self.assertEqual(normalized["components"][1]["id"], normalized["dependencies"][0]["target_id"])

    def test_cross_server_reference_is_rejected(self):
        self.data["servers"].append({"id": "other", "alias": "Otro servidor"})
        self.data["components"][1]["server_id"] = "other"

        with self.assertRaisesRegex(ValueError, "otro servidor"):
            normalize_initial_inventory(self.data)

    def test_owner_field_and_formula_alias_are_rejected(self):
        self.data["owner_id"] = "someone-else"
        with self.assertRaisesRegex(ValueError, "Esquema"):
            normalize_initial_inventory(self.data)
        del self.data["owner_id"]
        self.data["servers"][0]["alias"] = " =HYPERLINK('bad')"
        with self.assertRaisesRegex(ValueError, "caracteres"):
            normalize_initial_inventory(self.data)

    def test_invalid_dependency_is_rejected(self):
        self.data["dependencies"][0]["target_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "dependencia"):
            normalize_initial_inventory(self.data)

    def test_wrong_types_do_not_cause_server_error(self):
        self.data["systems"][0]["server_id"] = {"unexpected": "object"}
        with self.assertRaises(ValueError):
            normalize_initial_inventory(self.data)
        self.data["systems"][0]["server_id"] = "server-demo"
        self.data["schema_version"] = True
        with self.assertRaisesRegex(ValueError, "Esquema"):
            normalize_initial_inventory(self.data)

    def test_demo_lms_keeps_theme_plugin_and_internal_version(self):
        sample = json.loads((ROOT / "data/samples/demo_lms.json").read_text())
        normalized = normalize_initial_inventory(sample)
        ubuntu = next(x for x in normalized["components"] if x["name"] == "Ubuntu")
        botones = next(x for x in normalized["components"] if x["name"] == "Botones")
        self.assertEqual("22.04.5 LTS", ubuntu["version"])
        self.assertEqual("plugin", botones["component_type"])
        self.assertEqual("4.x", botones["version"])
        self.assertEqual("2022020801", botones["internal_version"])


if __name__ == "__main__":
    unittest.main()
