import json
import unittest
from pathlib import Path

from backend.services.action_report import build_action_report, build_intermediate_report
from backend.services.inventory import normalize_initial_inventory

ROOT = Path(__file__).resolve().parents[1]

class ActionReportTests(unittest.TestCase):
    def test_report_orders_moodle_upgrade_and_attaches_demo_ai(self):
        inventory = json.loads((ROOT / "data/samples/demo_infra.json").read_text())
        php = {"source_url": "https://www.php.net/releases/", "consulted_on": "2026-12-13",
               "releases": [{"version": "8.3.37", "branch": "8.3"}]}
        moodle = {"source_url": "https://download.moodle.org/releases/security/",
                  "consulted_on": "2026-12-13", "releases": [{"version": "4.5.17", "branch": "4.5"}]}
        report = build_action_report(inventory, php, moodle, "moodle-demo", include_ai=True)
        self.assertFalse(report["ready_to_apply"])
        self.assertNotIn("candidates", report)
        self.assertEqual("demo-lms:moodle-4.5", report["ai_research"]["scenario"])
        titles = [item["title"] for item in report["steps"]]
        self.assertLess(titles.index("Subir primero a Moodle 4.1"),
                        titles.index("Subir Moodle y Botones a 4.5"))
        self.assertLess(titles.index("Subir Moodle y Botones a 4.5"),
                        titles.index("Quedar en una configuración con soporte"))
        self.assertIn("Boost", report["steps"][2]["detail"])
        self.assertEqual("https://docs.moodle.org/all/es/Respaldo_del_sitio", report["steps"][0]["source_url"])
        normalized = normalize_initial_inventory(inventory)
        normalized_moodle = next(item for item in normalized["components"] if item["product_key"] == "moodle")
        normalized_report = build_action_report(normalized, php, moodle, normalized_moodle["id"], include_ai=True)
        self.assertEqual("demo-lms:moodle-4.5", normalized_report["ai_research"]["scenario"])

    def test_does_not_invent_plan_for_other_products(self):
        inventory = json.loads((ROOT / "data/samples/moodle_php.json").read_text())
        next(item for item in inventory["components"] if item["product_key"] == "moodle")["version"] = "4.5.0"
        self.assertIsNone(build_action_report(inventory, {}, {}))

    def test_intermediate_step_keeps_current_buttons_and_links_backup(self):
        inventory = json.loads((ROOT / "data/samples/demo_infra.json").read_text())
        report = build_intermediate_report(inventory, "moodle-demo", "4.1.22")
        self.assertEqual("https://docs.moodle.org/all/es/Respaldo_del_sitio", report["steps"][0]["source_url"])
        self.assertIn("Botones actual", report["steps"][-2]["detail"])
        self.assertIn("no recibe correcciones de seguridad", report["steps"][-1]["detail"])
