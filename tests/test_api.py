import copy
from datetime import date
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from backend.handlers.api import _read_support_catalog, handle_request


ROOT = Path(__file__).resolve().parents[1]
CLIENT_ID = "test-client"


class ConditionalConflict(Exception):
    response = {"Error": {"Code": "TransactionCanceledException"}}

class QuotaExceeded(Exception):
    response = {"Error": {"Code": "ConditionalCheckFailedException"}}


class FakeDynamoDB:
    def __init__(self):
        self.items = {}
        self.read_count = 0
        self.quota = {}

    def update_item(self, TableName, Key, UpdateExpression, ConditionExpression, ExpressionAttributeValues):
        key = (Key["PK"]["S"], Key["SK"]["S"])
        used = self.quota.get(key, 0)
        if used >= 3:
            raise QuotaExceeded()
        self.quota[key] = used + 1

    def get_item(self, TableName, Key, ConsistentRead):
        self.read_count += 1
        key = (Key["PK"]["S"], Key["SK"]["S"])
        return {"Item": copy.deepcopy(self.items[key])} if key in self.items else {}

    def transact_write_items(self, TransactItems):
        if all("Delete" in item for item in TransactItems):
            for operation in TransactItems:
                deletion = operation["Delete"]
                key = (deletion["Key"]["PK"]["S"], deletion["Key"]["SK"]["S"])
                item = self.items.get(key)
                values = deletion["ExpressionAttributeValues"]
                if (not item or item["revision"] != values[":rev"] or
                        item["epoch"] != values[":epoch"] or
                        (key[1] == "META" and item["state"]["S"] != "ACTIVE")):
                    raise ConditionalConflict()
            for operation in TransactItems:
                key = (operation["Delete"]["Key"]["PK"]["S"],
                       operation["Delete"]["Key"]["SK"]["S"])
                del self.items[key]
            return
        writes = [item["Put"]["Item"] for item in TransactItems]
        for operation in TransactItems:
            put = operation["Put"]
            item = put["Item"]
            key = (item["PK"]["S"], item["SK"]["S"])
            current = self.items.get(key)
            if put["ConditionExpression"] == "attribute_not_exists(PK)":
                if current:
                    raise ConditionalConflict()
            else:
                values = put["ExpressionAttributeValues"]
                if (not current or current["revision"] != values[":rev"] or
                        current["epoch"] != values[":epoch"]):
                    raise ConditionalConflict()
        for item in writes:
            self.items[(item["PK"]["S"], item["SK"]["S"])] = copy.deepcopy(item)


def event(route, user=None, body=None):
    result = {"routeKey": route, "requestContext": {}}
    if user:
        result["requestContext"]["authorizer"] = {"jwt": {"claims": {
            "sub": user, "token_use": "access", "client_id": CLIENT_ID,
        }}}
    if body is not None:
        result["body"] = json.dumps(body)
    return result


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.ddb = FakeDynamoDB()
        self.fixture = json.loads((ROOT / "data/samples/moodle_php.json").read_text())
        catalog = {"product_key": "php", "source_url": "https://www.php.net/releases/",
                   "consulted_on": "2026-12-13", "releases": [
                       {"version": "8.4.28", "branch": "8.4", "published_on": "2026-11-19"}]}
        mock = patch("backend.handlers.api.current_php_releases", return_value=catalog)
        mock.start()
        self.addCleanup(mock.stop)
        moodle = {"product_key": "moodle", "source_url": "https://moodledev.io/general/releases",
                  "consulted_on": "2026-12-13", "releases": [
                      {"version": "4.5.17", "branch": "4.5", "source_url": "https://download.moodle.org/releases/security/"}]}
        moodle_mock = patch("backend.handlers.api.current_moodle_releases", return_value=moodle)
        moodle_mock.start()
        self.addCleanup(moodle_mock.stop)
        smtp_mock = patch("backend.handlers.api.current_smtp_release", return_value={
            "slug": "wp-mail-smtp", "name": "WP Mail SMTP", "version": "4.11.0",
            "requires": "5.5", "tested": "7.2", "requires_php": "7.4",
            "source_url": "https://wordpress.org/plugins/wp-mail-smtp/", "consulted_on": "2026-12-13",
        })
        smtp_mock.start()
        self.addCleanup(smtp_mock.stop)

    def call(self, request, bedrock=None):
        response = handle_request(request, self.ddb, "test-table", CLIENT_ID, bedrock)
        self.assertEqual("no-store", response["headers"]["Cache-Control"])
        return response["statusCode"], json.loads(response["body"])

    def test_private_combination_covers_operating_system_and_backup(self):
        sample = json.loads((ROOT / "data/samples/demo_infra.json").read_text())
        status, imported = self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": sample}))
        self.assertEqual(201, status)
        ids = {item["name"]: item["id"] for item in imported["inventory"]["components"]
               if item["server_id"] == imported["inventory"]["servers"][0]["id"]}
        status, result = self.call(event("POST /v1/simulations", "user-a", {
            "component_id": ids["Moodle"], "target_version": "4.5.17",
            "drafts": [{"component_id": ids["Ubuntu"], "version": "24.04 LTS"}]}))
        self.assertEqual(200, status)
        self.assertTrue(any(i["component_id"] == ids["Ubuntu"] for i in result["unknowns"]))
        self.assertEqual("Ubuntu Server", result["action_report"]["steps"][0]["guides"][0]["label"])
        self.assertEqual(imported["inventory"], self.call(event("GET /v1/inventory", "user-a"))[1]["inventory"])

    def test_anonymous_request_cannot_read_database(self):
        status, _ = self.call(event("GET /v1/inventory"))
        self.assertEqual(401, status)
        self.assertEqual(0, self.ddb.read_count)

    def test_research_uses_only_own_component_and_daily_limit(self):
        class FakeBedrock:
            def converse(self, **kwargs):
                return {"output": {"message": {"content": [{"text": json.dumps({
                    "claim": "compatible", "evidence": "Tema ficticio 2.1 supports Moodle 4.5",
                    "explanation": "El fragmento lo indica."})}]}}}

        sample = json.loads((ROOT / "data/samples/demo_lms.json").read_text())
        for component in sample["components"]:
            if component["name"] == "Edumy":
                component["name"] = "Tema ficticio"
                component["version"] = "2.1"
        status, imported = self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": sample}))
        self.assertEqual(201, status)
        component_id = next(x["id"] for x in imported["inventory"]["components"]
                            if x["name"] == "Tema ficticio")
        body = {"component_id": component_id, "target_version": "4.5.17",
                "source_url": "https://example.org/docs",
                "source_text": "Tema ficticio 2.1 supports Moodle 4.5 and includes updated pages."}
        self.assertEqual(401, self.call(event("POST /v1/research", body=body), FakeBedrock())[0])
        self.assertEqual(404, self.call(event("POST /v1/research", "user-b", body), FakeBedrock())[0])
        self.assertEqual({}, self.ddb.quota)
        body["source_url"] = "https://127.0.0.1/docs"
        self.assertEqual(422, self.call(event("POST /v1/research", "user-a", body), FakeBedrock())[0])
        self.assertEqual({}, self.ddb.quota)
        body["source_url"] = "https://example.org/docs"
        for _ in range(3):
            status, result = self.call(event("POST /v1/research", "user-a", body), FakeBedrock())
            self.assertEqual(200, status)
            self.assertEqual("user_supplied_unverified", result["verification"])
        self.assertEqual(429, self.call(event("POST /v1/research", "user-a", body), FakeBedrock())[0])

    def test_only_the_two_known_clients_can_read(self):
        request = event("GET /v1/inventory", "user-a")
        request["requestContext"]["authorizer"]["jwt"]["claims"]["client_id"] = "browser-client"
        response = handle_request(request, self.ddb, "test-table", {CLIENT_ID, "browser-client"})
        self.assertEqual(200, response["statusCode"])
        request["requestContext"]["authorizer"]["jwt"]["claims"]["client_id"] = "unknown-client"
        response = handle_request(request, self.ddb, "test-table", {CLIENT_ID, "browser-client"})
        self.assertEqual(401, response["statusCode"])

    def test_import_is_private_and_simulation_does_not_write(self):
        status, imported = self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": self.fixture,
        }))
        self.assertEqual(201, status)
        php_id = next(x["id"] for x in imported["inventory"]["components"]
                      if x["product_key"] == "php")
        before = copy.deepcopy(self.ddb.items)

        status, own = self.call(event("GET /v1/inventory", "user-a"))
        self.assertEqual(200, status)
        self.assertEqual(1, own["revision"])
        status, other = self.call(event("GET /v1/inventory", "user-b"))
        self.assertEqual(200, status)
        self.assertEqual([], other["inventory"]["components"])

        status, simulation = self.call(event("POST /v1/simulations", "user-a", {
            "component_id": php_id, "target_version": "8.4.28",
        }))
        self.assertEqual(200, status)
        self.assertEqual("blocked", simulation["result"])
        self.assertEqual("verified", simulation["target_version_available"])
        self.assertEqual(before, self.ddb.items)

        status, _ = self.call(event("POST /v1/simulations", "user-b", {
            "component_id": php_id, "target_version": "8.4.28",
        }))
        self.assertEqual(404, status)

    def test_private_combination_uses_only_a_temporary_copy(self):
        inventory = json.loads((ROOT / "data/samples/demo_infra.json").read_text())
        status, imported = self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": inventory,
        }))
        self.assertEqual(201, status)
        before = copy.deepcopy(self.ddb.items)
        moodle = next(item for item in imported["inventory"]["components"] if item["name"] == "Moodle")
        ids = {item["name"]: item["id"] for item in imported["inventory"]["components"]
               if item["server_id"] == moodle["server_id"]}
        with patch("backend.handlers.api.current_php_releases", return_value={
            "product_key": "php", "source_url": "https://www.php.net/releases/",
            "consulted_on": "2026-12-13", "releases": [
                {"version": "8.3.37", "branch": "8.3", "published_on": "2026-11-19"}]}):
            status, result = self.call(event("POST /v1/simulations", "user-a", {
                "component_id": ids["Moodle"], "target_version": "4.5.17",
                "drafts": [{"component_id": ids["PHP"], "version": "8.3.37"},
                           {"component_id": ids["Botones"], "version": "4.5",
                            "internal_version": "2025110405"}],
            }))
        self.assertEqual(200, status)
        self.assertEqual({ids["Moodle"]}, {item["component_id"] for item in result["blockers"]})
        self.assertEqual("Moodle", result["target_name"])
        self.assertEqual(before, self.ddb.items)
        self.assertEqual(404, self.call(event("POST /v1/simulations", "user-b", {
            "component_id": ids["Moodle"], "target_version": "4.5.17", "drafts": [],
        }))[0])

    def test_second_initial_import_conflicts_without_overwrite(self):
        request = event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": self.fixture,
        })
        self.assertEqual(201, self.call(request)[0])
        before = copy.deepcopy(self.ddb.items)
        self.assertEqual(409, self.call(request)[0])
        self.assertEqual(before, self.ddb.items)

    def test_replaces_only_own_inventory_with_matching_revision(self):
        self.assertEqual(201, self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": self.fixture,
        }))[0])
        self.assertEqual(404, self.call(event("POST /v1/inventory/replace", "user-b", {
            "expected_revision": 1, "inventory": self.fixture,
        }))[0])
        demo = json.loads((ROOT / "data/samples/demo_infra.json").read_text())
        status, replaced = self.call(event("POST /v1/inventory/replace", "user-a", {
            "expected_revision": 1, "inventory": demo,
        }))
        self.assertEqual(200, status)
        self.assertEqual(2, replaced["revision"])
        self.assertEqual(2, len(replaced["inventory"]["servers"]))
        self.assertEqual(409, self.call(event("POST /v1/inventory/replace", "user-a", {
            "expected_revision": 1, "inventory": demo,
        }))[0])
        self.assertEqual(2, self.call(event("GET /v1/inventory", "user-a"))[1]["revision"])
        smtp_id = next(item["id"] for item in replaced["inventory"]["components"]
                       if item["name"] == "WP Mail SMTP")
        status, simulation = self.call(event("POST /v1/simulations", "user-a", {
            "component_id": smtp_id, "target_version": "4.11.0",
        }))
        self.assertEqual(200, status)
        self.assertEqual("no_known_conflicts", simulation["result"])
        self.assertEqual("demo-tienda", simulation["scope"]["server_alias"])

    def test_support_alerts_are_private_and_do_not_change_inventory(self):
        status, _ = self.call(event("GET /v1/alerts"))
        self.assertEqual(401, status)
        self.assertEqual(0, self.ddb.read_count)
        self.assertEqual(201, self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": self.fixture,
        }))[0])
        before = copy.deepcopy(self.ddb.items)
        status, own = self.call(event("GET /v1/alerts", "user-a"))
        self.assertEqual(200, status)
        self.assertEqual(1, own["inventory_revision"])
        self.assertEqual("local", own["catalog"]["origin"])
        php = next(x for x in own["alerts"] if x["component_name"] == "PHP")
        self.assertIn(php["status"], {"near_end", "ended"})
        self.assertEqual("https://www.php.net/supported-versions.php", php["source"]["url"])
        unknown = next(x for x in own["alerts"] if x["component_name"] == "Moodle")
        self.assertEqual("unknown", unknown["status"])
        status, other = self.call(event("GET /v1/alerts", "user-b"))
        self.assertEqual(200, status)
        self.assertEqual([], other["alerts"])
        self.assertEqual(before, self.ddb.items)

    def test_alerts_use_the_last_valid_shared_catalog(self):
        catalog = json.loads((ROOT / "data/catalogs/php_support.json").read_text())
        catalog["products"][0]["consulted_on"] = "2026-12-13"
        catalog["products"][0]["source_kind"] = "external_snapshot"
        catalog["products"][0]["source_url"] = "https://endoflife.date/api/v1/products/php/"
        self.ddb.items[("CATALOG#SUPPORT", "PHP")] = {
            "payload": {"S": json.dumps(catalog)},
        }
        status, result = self.call(event("GET /v1/alerts", "user-a"))
        self.assertEqual(200, status)
        self.assertEqual("scheduled", result["catalog"]["origin"])
        self.assertEqual([], result["alerts"])

    def test_delete_requires_owner_and_current_revision(self):
        self.assertEqual(201, self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": self.fixture,
        }))[0])
        request = event("DELETE /v1/inventory", "user-b", {"expected_revision": 1})
        self.assertEqual(404, self.call(request)[0])
        request = event("DELETE /v1/inventory", "user-a", {"expected_revision": 2})
        self.assertEqual(409, self.call(request)[0])
        request = event("DELETE /v1/inventory", "user-a", {"expected_revision": 1})
        status, result = self.call(request)
        self.assertEqual(200, status)
        self.assertTrue(result["deleted"])
        self.assertEqual({}, self.ddb.items)
        self.assertEqual(404, self.call(request)[0])
        self.assertEqual(201, self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": self.fixture,
        }))[0])

    def test_old_catalog_is_marked_as_stale(self):
        catalog = json.loads((ROOT / "data/catalogs/php_support.json").read_text())
        catalog["products"][0]["consulted_on"] = "2026-12-01"
        self.ddb.items[("CATALOG#SUPPORT", "PHP")] = {
            "payload": {"S": json.dumps(catalog)},
        }
        _, state = _read_support_catalog(self.ddb, "test-table", date(2026, 12, 13))
        self.assertTrue(state["stale"])
        self.assertEqual("2026-12-01", state["consulted_on"])

    def test_owner_field_and_duplicate_json_key_are_rejected(self):
        manipulated = copy.deepcopy(self.fixture)
        manipulated["owner_id"] = "user-b"
        status, _ = self.call(event("POST /v1/inventory/import", "user-a", {
            "expected_revision": 0, "inventory": manipulated,
        }))
        self.assertEqual(422, status)
        request = event("POST /v1/simulations", "user-a")
        request["body"] = '{"component_id":"a","component_id":"b","target_version":"8.4"}'
        self.assertEqual(422, self.call(request)[0])
        self.assertEqual({}, self.ddb.items)


if __name__ == "__main__":
    unittest.main()
