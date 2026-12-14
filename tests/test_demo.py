import json
from hashlib import sha256
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile

from backend.handlers.demo import handle_request
from backend.services.demo import get_demo_inventory
from scripts.build_frontend import build
from scripts.package_demo import package

class DemoTests(unittest.TestCase):
    def setUp(self):
        catalog = {"product_key": "php", "source_url": "https://www.php.net/releases/",
                   "consulted_on": "2026-12-13", "releases": [
                       {"version": "8.2.36", "branch": "8.2", "published_on": "2026-11-19"},
                       {"version": "8.3.37", "branch": "8.3", "published_on": "2026-11-19"}]}
        mock = patch("backend.handlers.demo.current_php_releases", return_value=catalog)
        mock.start()
        self.addCleanup(mock.stop)
        moodle = {"product_key": "moodle", "source_url": "https://moodledev.io/general/releases",
                  "consulted_on": "2026-12-13", "releases": [
                      {"version": "5.3.2", "branch": "5.3", "source_url": "https://download.moodle.org/releases/latest/"},
                      {"version": "4.5.17", "branch": "4.5", "source_url": "https://download.moodle.org/releases/security/"},
                      {"version": "4.1.22", "branch": "4.1", "source_url": "https://moodledev.io/general/releases", "status": "legacy"}]}
        moodle_mock = patch("backend.handlers.demo.current_moodle_releases", return_value=moodle)
        moodle_mock.start()
        self.addCleanup(moodle_mock.stop)
        smtp_mock = patch("backend.handlers.demo.current_smtp_release", return_value={
            "slug": "wp-mail-smtp", "name": "WP Mail SMTP", "version": "4.11.0",
            "requires": "5.5", "tested": "7.2", "requires_php": "7.4",
            "source_url": "https://wordpress.org/plugins/wp-mail-smtp/", "consulted_on": "2026-12-13",
        })
        smtp_mock.start()
        self.addCleanup(smtp_mock.stop)

    def test_public_demo_uses_only_the_fictional_example(self):
        first = get_demo_inventory()
        first["components"].clear()
        response = handle_request({"routeKey": "GET /demo/inventory"})
        data = json.loads(response["body"])
        self.assertEqual(200, response["statusCode"])
        self.assertEqual(14, len(data["components"]))
        self.assertEqual(2, len(data["servers"]))
        self.assertEqual("demo-lms", data["servers"][0]["alias"])
        botones = next(item for item in data["components"] if item["id"] == "botones-demo")
        self.assertEqual("plugin", botones["component_type"])
        self.assertEqual("2022020801", botones["internal_version"])
        self.assertNotIn("owner_id", response["body"])

    def test_demo_simulation_is_read_only_and_rejects_other_components(self):
        before = get_demo_inventory()
        request = {"routeKey": "POST /demo/simulate", "body": json.dumps({
            "component_id": "php-demo", "target_version": "8.2.36"
        })}
        response = handle_request(request)
        result = json.loads(response["body"])
        self.assertEqual(200, response["statusCode"])
        self.assertEqual("blocked", result["result"])
        self.assertEqual(1, len(result["blockers"]))
        self.assertEqual("verified", result["target_version_available"])
        self.assertNotIn("action_report", result)
        self.assertGreaterEqual(len(result["unknowns"]), 2)
        self.assertFalse(result["inventory_modified"])
        self.assertEqual(before, get_demo_inventory())
        request["body"] = json.dumps({"component_id": "id-privado", "target_version": "8.4.0"})
        self.assertEqual(422, handle_request(request)["statusCode"])

    def test_official_versions_route_and_unpublished_target(self):
        response = handle_request({"routeKey": "GET /demo/versions"})
        self.assertEqual("8.2.36", json.loads(response["body"])["releases"][0]["version"])
        request = {"routeKey": "POST /demo/simulate", "body": json.dumps({
            "component_id": "php-demo", "target_version": "9.9.9"})}
        self.assertEqual(422, handle_request(request)["statusCode"])
        moodle = handle_request({"routeKey": "GET /demo/moodle-versions"})
        self.assertEqual(3, len(json.loads(moodle["body"])["releases"]))
        request["body"] = json.dumps({"component_id": "moodle-demo", "target_version": "4.5.17"})
        result = json.loads(handle_request(request)["body"])
        self.assertEqual("verified", result["target_version_available"])
        self.assertEqual(3, len(result["blockers"]))
        self.assertEqual("demo-lms:moodle-4.5", result["action_report"]["ai_research"]["scenario"])
        request["body"] = json.dumps({"component_id": "moodle-demo", "target_version": "4.1.22"})
        intermediate = json.loads(handle_request(request)["body"])
        self.assertEqual("verified", intermediate["target_version_available"])
        self.assertEqual([], intermediate["blockers"])
        self.assertTrue(any(item.get("kind") == "security_notice" for item in intermediate["unknowns"]))
        self.assertIn("4.1.22", intermediate["action_report"]["steps"][-2]["title"])
        request["body"] = json.dumps({"component_id": "moodle-demo", "target_version": "5.3.2"})
        newer = json.loads(handle_request(request)["body"])
        self.assertEqual("blocked", newer["result"])
        self.assertGreaterEqual(len(newer["blockers"]), 4)
        self.assertNotIn("action_report", newer)

    def test_moodle_reports_pass_and_block_for_mariadb_floor(self):
        for version, expected in [("10.6.6", "blocked"), ("10.6.7", "pass")]:
            response = handle_request({"routeKey": "POST /demo/simulate", "body": json.dumps({
                "component_id": "moodle-demo", "target_version": "4.5.17",
                "drafts": [{"component_id": "mariadb-demo", "version": version}]})})
            result = json.loads(response["body"])
            row = next(r for r in result["compatibility"] if r["component_id"] == "mariadb-demo")
            self.assertEqual(expected, row["status"])
            self.assertFalse(any(u["component_id"] == "mariadb-demo" for u in result["unknowns"]))

    def test_combined_versions_are_checked_without_changing_inventory(self):
        before = get_demo_inventory()
        request = {"routeKey": "POST /demo/simulate", "body": json.dumps({
            "component_id": "moodle-demo", "target_version": "4.5.17",
            "drafts": [
                {"component_id": "php-demo", "version": "8.3.37"},
                {"component_id": "botones-demo", "version": "4.5", "internal_version": "2025110405"},
            ],
        })}
        response = handle_request(request)
        result = json.loads(response["body"])
        self.assertEqual(200, response["statusCode"])
        self.assertEqual({"moodle-demo"}, {item["component_id"] for item in result["blockers"]})
        self.assertEqual(2, len(result["scenario_changes"]))
        self.assertIn("combinación", result["action_report"]["summary"])
        self.assertNotIn("ai_research", result["action_report"])
        self.assertEqual(before, get_demo_inventory())
        request["body"] = json.dumps({"component_id": "moodle-demo", "target_version": "4.5.17",
                                      "drafts": [{"component_id": "php-shop", "version": "8.3.37"}]})
        self.assertEqual(422, handle_request(request)["statusCode"])

    @patch("backend.services.wordpress_plugin.wordpress_catalog", return_value={"releases": []})
    def test_backup_is_first_for_every_demo_component(self, catalog):
        for item in get_demo_inventory()["components"]:
            with self.subTest(component=item["name"]):
                version = {"Moodle": "4.5.17", "PHP": "8.2.36", "WP Mail SMTP": "4.11.0"}.get(item["name"], "9.0")
                response = handle_request({"routeKey": "POST /demo/simulate", "body": json.dumps({
                    "component_id": item["id"], "target_version": version})})
                self.assertEqual(200, response["statusCode"])
                result = json.loads(response["body"])
                first = (result.get("action_report") or {}).get("steps", result["actions"])[0]
                self.assertEqual("Cómo hacer el respaldo", first["source_label"])
                self.assertIn("restaur", first["detail"].lower())
                self.assertTrue(first["source_url"].startswith("https://"))
                if item["component_type"] == "os":
                    self.assertEqual("Ubuntu Server", first["guides"][0]["label"])
                    self.assertGreaterEqual(len(first["guides"]), 2)

    def test_os_change_covers_all_apps_even_without_explicit_dependencies(self):
        inventory = get_demo_inventory()
        inventory["systems"].append({"id": "second", "alias": "Portal", "server_id": "server-shop"})
        with patch("backend.handlers.demo.get_demo_inventory", return_value=inventory):
            response = handle_request({"routeKey": "POST /demo/simulate", "body": json.dumps({
                "component_id": "ubuntu-shop", "target_version": "26.04 LTS"})})
        result = json.loads(response["body"])
        self.assertEqual("unknown", result["result"])
        self.assertCountEqual(["Portal", "Tienda WordPress"], result["scope"]["affected_system_aliases"])
        self.assertEqual(2, len(result["unknowns"]))
        self.assertIn("MariaDB", result["unknowns"][0]["reason"])
        self.assertFalse(result["inventory_modified"])

    def test_os_and_application_use_proposed_versions(self):
        before = get_demo_inventory()
        response = handle_request({"routeKey": "POST /demo/simulate", "body": json.dumps({
            "component_id": "moodle-demo", "target_version": "4.5.17",
            "drafts": [{"component_id": "ubuntu-demo", "version": "24.04 LTS"},
                       {"component_id": "php-demo", "version": "8.3.37"}]})})
        result = json.loads(response["body"])
        self.assertEqual("blocked", result["result"])
        os_notice = next(i for i in result["unknowns"] if i["component_id"] == "ubuntu-demo")
        self.assertIn("24.04 LTS", os_notice["reason"])
        self.assertIn("PHP 8.3.37", os_notice["reason"])
        self.assertEqual(before, get_demo_inventory())

    def test_smtp_update_is_scoped_to_wordpress_server(self):
        release = json.loads(handle_request({"routeKey": "GET /demo/wp-mail-smtp-version"})["body"])
        request = {"routeKey": "POST /demo/simulate", "body": json.dumps({
            "component_id": "smtp-shop", "target_version": release["version"],
        })}
        result = json.loads(handle_request(request)["body"])
        self.assertEqual("no_known_conflicts", result["result"])
        self.assertEqual("demo-tienda", result["scope"]["server_alias"])
        self.assertEqual(["Tienda WordPress"], result["scope"]["affected_system_aliases"])
        self.assertEqual([], result["blockers"])
        self.assertEqual("Cómo hacer el respaldo", result["actions"][0]["source_label"])
        self.assertFalse(result["inventory_modified"])

    def test_demo_rejects_extra_fields_and_large_payloads(self):
        base = {"routeKey": "POST /demo/simulate"}
        for body in ('{"component_id":"php-demo","target_version":"8.4.0","owner_id":"x"}',
                     '{"component_id":"php-demo","component_id":"moodle-demo","target_version":"8.4.0"}',
                     "x" * 1025):
            self.assertEqual(422, handle_request({**base, "body": body})["statusCode"])

    def test_demo_package_excludes_private_api(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "demo.zip"
            package(output)
            with ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertIn("backend/handlers/demo.py", names)
                self.assertIn("backend/services/scenario.py", names)
                self.assertIn("data/samples/demo_infra.json", names)
                self.assertIn("data/research/demo_moodle45_ai.json", names)
                self.assertNotIn("backend/handlers/api.py", names)
                self.assertNotIn("backend/services/inventory.py", names)

    def test_frontend_package_contains_only_public_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "site.zip"
            build(output, "https://example123.execute-api.us-east-2.amazonaws.com",
                  "https://private123.execute-api.us-east-2.amazonaws.com",
                  "https://cognito-idp.us-east-2.amazonaws.com/us-east-2_H70znq4m1",
                  "4bp8fmc3rqscc71ehqnqidgtjk",
                  "https://wayahead-demo.auth.us-east-2.amazoncognito.com")
            with ZipFile(output) as archive:
                self.assertEqual({"demo.html", "preview.bundle.js", "demo-example.json", "index.html", "app.js", "inventory-view.js", "impact.js", "styles.css", "favicon.svg", "private.html", "private.bundle.js", "inventory-template.csv", "config.js", "private-config.js", "customHttp.yml"}, set(archive.namelist()))
                demo = archive.read("demo.html").decode()
                template_version = sha256(archive.read("inventory-template.csv")).hexdigest()[:12]
                template_link = f'/inventory-template.csv?v={template_version}'
                self.assertIn(template_link, demo)
                self.assertIn(template_link, archive.read("private.html").decode())
                self.assertIn("/preview.bundle.js", demo)
                for private in ["/private-config.js", "private.bundle.js", "Cognito", "delete-inventory", "csv-import"]:
                    self.assertNotIn(private, demo)
                self.assertNotIn(b"/v1/", archive.read("preview.bundle.js"))
                sample = json.loads(archive.read("demo-example.json"))
                self.assertEqual(get_demo_inventory(), sample["inventory"])
                self.assertTrue(sample["alerts"]["alerts"])
                self.assertIn("connect-src 'self' https://example123.execute-api.us-east-2.amazonaws.com", archive.read("customHttp.yml").decode())
                self.assertIn("https://cognito-idp.us-east-2.amazonaws.com", archive.read("customHttp.yml").decode())
                self.assertNotIn("wayahead-private", archive.read("config.js").decode())
                self.assertNotIn("ClientSecret", archive.read("private-config.js").decode())
        with self.assertRaises(ValueError):
            build(Path(directory) / "invalid.zip", "https://example.com", "bad", "bad", "bad", "bad")

if __name__ == "__main__":
    unittest.main()
