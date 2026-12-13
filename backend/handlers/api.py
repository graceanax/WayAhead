"""API privada para importar, consultar y simular inventarios."""

import base64
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from backend.services.inventory import normalize_initial_inventory
from backend.services.alerts import build_support_alerts
from backend.services.simulation import add_scope, simulate_version_change
from backend.services.scenario import prepare_scenario
from backend.services.php_releases import current_php_releases
from backend.services.moodle_releases import current_moodle_releases
from backend.services.action_report import build_action_report, build_intermediate_report, build_combination_report
from backend.services.document_research import research_document, validate_research_input
from backend.services.wordpress_plugin import assess_smtp_update, current_smtp_release


MAX_BODY_BYTES = 1_000_000
RULES_PATH = Path(__file__).resolve().parents[2] / "data/catalogs/compatibility.json"
SUPPORT_PATH = Path(__file__).resolve().parents[2] / "data/catalogs/php_support.json"


def _json_response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
        "body": json.dumps(body, ensure_ascii=False, separators=(",", ":")),
    }


def _error(status, code, message):
    return _json_response(status, {"error": {"code": code, "message": message}})


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Campo JSON duplicado")
        result[key] = value
    return result


def _parse_body(event):
    raw = event.get("body")
    if not isinstance(raw, str):
        raise ValueError("Cuerpo JSON requerido")
    if event.get("isBase64Encoded"):
        raw_bytes = base64.b64decode(raw, validate=True)
    else:
        raw_bytes = raw.encode("utf-8")
    if len(raw_bytes) > MAX_BODY_BYTES:
        raise OverflowError("Solicitud demasiado grande")
    return json.loads(
        raw_bytes.decode("utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Número inválido")),
    )


def _get_record(ddb, table_name, pk, sk):
    return ddb.get_item(
        TableName=table_name,
        Key={"PK": {"S": pk}, "SK": {"S": sk}},
        ConsistentRead=True,
    ).get("Item")


def _read_inventory(ddb, table_name, pk):
    meta = _get_record(ddb, table_name, pk, "META")
    item = _get_record(ddb, table_name, pk, "INVENTORY")
    if not meta and not item:
        return None, 0
    if (not meta or not item or meta.get("state", {}).get("S") != "ACTIVE" or
            meta.get("epoch", {}).get("S") != item.get("epoch", {}).get("S")):
        raise RuntimeError("Espacio privado no disponible")
    return json.loads(item["payload"]["S"]), int(item["revision"]["N"])


def _read_support_catalog(ddb, table_name, as_of):
    """Usa la última consulta válida o la copia local si aún no existe."""
    item = _get_record(ddb, table_name, "CATALOG#SUPPORT", "PHP")
    if item:
        catalog = json.loads(item["payload"]["S"])
        origin = "scheduled"
    else:
        catalog = json.loads(SUPPORT_PATH.read_text(encoding="utf-8"))
        origin = "local"
    product = next(x for x in catalog["products"] if x["product_key"] == "php")
    consulted_on = date.fromisoformat(product["consulted_on"])
    age_days = (as_of - consulted_on).days
    return catalog, {
        "origin": origin,
        "consulted_on": consulted_on.isoformat(),
        "stale": age_days < 0 or age_days > 2,
    }


def handle_request(event, ddb, table_name, app_client_ids, bedrock=None):
    claims = (
        event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
    )
    owner = claims.get("sub")
    client_id = claims.get("client_id")
    if isinstance(app_client_ids, str):
        app_client_ids = {app_client_ids}
    if (not isinstance(owner, str) or not owner or
            claims.get("token_use") != "access" or
            not isinstance(client_id, str) or client_id not in app_client_ids):
        return _error(401, "UNAUTHORIZED", "Sesión no válida")
    pk = "USER#" + owner
    route = event.get("routeKey")

    if route == "GET /v1/inventory":
        inventory, revision = _read_inventory(ddb, table_name, pk)
        return _json_response(200, {
            "revision": revision,
            "inventory": inventory if inventory is not None else {
                "schema_version": 1, "servers": [], "systems": [],
                "components": [], "dependencies": [],
            },
        })

    if route == "GET /v1/versions":
        try:
            return _json_response(200, current_php_releases())
        except (ValueError, OSError, UnicodeError):
            return _error(503, "SOURCE_UNAVAILABLE", "No se pudo consultar php.net")

    if route == "GET /v1/moodle-versions":
        try:
            return _json_response(200, current_moodle_releases())
        except (ValueError, OSError, UnicodeError):
            return _error(503, "SOURCE_UNAVAILABLE", "No se pudo consultar Moodle")

    if route == "GET /v1/wp-mail-smtp-version":
        try:
            return _json_response(200, current_smtp_release())
        except (ValueError, OSError, UnicodeError):
            return _error(503, "SOURCE_UNAVAILABLE", "No se pudo consultar WordPress.org")

    if route == "GET /v1/alerts":
        inventory, revision = _read_inventory(ddb, table_name, pk)
        as_of = datetime.now(timezone.utc).date()
        catalog, catalog_state = _read_support_catalog(ddb, table_name, as_of)
        if inventory is None:
            return _json_response(200, {
                "inventory_revision": revision,
                "as_of": as_of.isoformat(),
                "catalog": catalog_state,
                "alerts": [],
            })
        result = build_support_alerts(inventory, catalog, as_of)
        return _json_response(200, {
            "inventory_revision": revision, "catalog": catalog_state, **result,
        })

    if route == "POST /v1/inventory/import":
        try:
            body = _parse_body(event)
            if (not isinstance(body, dict) or set(body) != {"expected_revision", "inventory"} or
                    type(body["expected_revision"]) is not int or body["expected_revision"] != 0):
                raise ValueError("Contrato de importación inválido")
            inventory = normalize_initial_inventory(body["inventory"])
        except OverflowError:
            return _error(413, "TOO_LARGE", "Solicitud demasiado grande")
        except (ValueError, TypeError, UnicodeError, RecursionError, base64.binascii.Error):
            return _error(422, "INVALID_INVENTORY", "Inventario inválido")

        epoch = uuid4().hex
        payload = json.dumps(inventory, ensure_ascii=False, separators=(",", ":"))
        try:
            ddb.transact_write_items(TransactItems=[
                {"Put": {
                    "TableName": table_name,
                    "Item": {
                        "PK": {"S": pk}, "SK": {"S": "META"},
                        "state": {"S": "ACTIVE"}, "revision": {"N": "1"},
                        "epoch": {"S": epoch},
                    },
                    "ConditionExpression": "attribute_not_exists(PK)",
                }},
                {"Put": {
                    "TableName": table_name,
                    "Item": {
                        "PK": {"S": pk}, "SK": {"S": "INVENTORY"},
                        "payload": {"S": payload}, "revision": {"N": "1"},
                        "epoch": {"S": epoch},
                    },
                    "ConditionExpression": "attribute_not_exists(PK)",
                }},
            ])
        except Exception as exc:
            if getattr(exc, "response", {}).get("Error", {}).get("Code") == "TransactionCanceledException":
                return _error(409, "INVENTORY_EXISTS", "El inventario inicial ya existe")
            raise
        return _json_response(201, {"revision": 1, "inventory": inventory})

    if route == "POST /v1/inventory/replace":
        try:
            body = _parse_body(event)
            if (not isinstance(body, dict) or set(body) != {"expected_revision", "inventory"} or
                    type(body["expected_revision"]) is not int or body["expected_revision"] < 1):
                raise ValueError("Contrato de reemplazo inválido")
            inventory = normalize_initial_inventory(body["inventory"])
        except OverflowError:
            return _error(413, "TOO_LARGE", "Solicitud demasiado grande")
        except (ValueError, TypeError, UnicodeError, RecursionError, base64.binascii.Error):
            return _error(422, "INVALID_INVENTORY", "Inventario inválido")
        current, revision = _read_inventory(ddb, table_name, pk)
        if current is None:
            return _error(404, "NOT_FOUND", "Inventario no encontrado")
        if revision != body["expected_revision"]:
            return _error(409, "REVISION_CONFLICT", "El inventario cambió; vuelve a cargarlo")
        meta = _get_record(ddb, table_name, pk, "META")
        epoch = meta["epoch"]["S"]
        next_epoch = uuid4().hex
        next_revision = revision + 1
        payload = json.dumps(inventory, ensure_ascii=False, separators=(",", ":"))
        try:
            ddb.transact_write_items(TransactItems=[
                {"Put": {
                    "TableName": table_name,
                    "Item": {"PK": {"S": pk}, "SK": {"S": "META"},
                             "state": {"S": "ACTIVE"}, "revision": {"N": str(next_revision)},
                             "epoch": {"S": next_epoch}},
                    "ConditionExpression": "#state = :active AND revision = :rev AND epoch = :epoch",
                    "ExpressionAttributeNames": {"#state": "state"},
                    "ExpressionAttributeValues": {":active": {"S": "ACTIVE"},
                                                  ":rev": {"N": str(revision)}, ":epoch": {"S": epoch}},
                }},
                {"Put": {
                    "TableName": table_name,
                    "Item": {"PK": {"S": pk}, "SK": {"S": "INVENTORY"},
                             "payload": {"S": payload}, "revision": {"N": str(next_revision)},
                             "epoch": {"S": next_epoch}},
                    "ConditionExpression": "revision = :rev AND epoch = :epoch",
                    "ExpressionAttributeValues": {":rev": {"N": str(revision)}, ":epoch": {"S": epoch}},
                }},
            ])
        except Exception as exc:
            if getattr(exc, "response", {}).get("Error", {}).get("Code") == "TransactionCanceledException":
                return _error(409, "REVISION_CONFLICT", "El inventario cambió; vuelve a cargarlo")
            raise
        return _json_response(200, {"revision": next_revision, "inventory": inventory})

    if route == "DELETE /v1/inventory":
        try:
            body = _parse_body(event)
            if (not isinstance(body, dict) or set(body) != {"expected_revision"} or
                    type(body["expected_revision"]) is not int or
                    body["expected_revision"] < 1):
                raise ValueError("Contrato de eliminación inválido")
        except OverflowError:
            return _error(413, "TOO_LARGE", "Solicitud demasiado grande")
        except (ValueError, TypeError, UnicodeError, RecursionError, base64.binascii.Error):
            return _error(422, "INVALID_REQUEST", "Solicitud de eliminación inválida")
        inventory, revision = _read_inventory(ddb, table_name, pk)
        if inventory is None:
            return _error(404, "NOT_FOUND", "Inventario no encontrado")
        if revision != body["expected_revision"]:
            return _error(409, "REVISION_CONFLICT", "El inventario cambió; vuelve a cargarlo")
        meta = _get_record(ddb, table_name, pk, "META")
        if not meta:
            return _error(409, "REVISION_CONFLICT", "El inventario cambió; vuelve a cargarlo")
        epoch = meta["epoch"]["S"]
        condition = "#state = :active AND revision = :rev AND epoch = :epoch"
        values = {
            ":active": {"S": "ACTIVE"}, ":rev": {"N": str(revision)},
            ":epoch": {"S": epoch},
        }
        try:
            ddb.transact_write_items(TransactItems=[
                {"Delete": {
                    "TableName": table_name,
                    "Key": {"PK": {"S": pk}, "SK": {"S": "META"}},
                    "ConditionExpression": condition,
                    "ExpressionAttributeNames": {"#state": "state"},
                    "ExpressionAttributeValues": values,
                }},
                {"Delete": {
                    "TableName": table_name,
                    "Key": {"PK": {"S": pk}, "SK": {"S": "INVENTORY"}},
                    "ConditionExpression": "revision = :rev AND epoch = :epoch",
                    "ExpressionAttributeValues": {
                        ":rev": {"N": str(revision)}, ":epoch": {"S": epoch},
                    },
                }},
            ])
        except Exception as exc:
            if getattr(exc, "response", {}).get("Error", {}).get("Code") == "TransactionCanceledException":
                return _error(409, "REVISION_CONFLICT", "El inventario cambió; vuelve a cargarlo")
            raise
        return _json_response(200, {"deleted": True})

    if route == "POST /v1/simulations":
        try:
            body = _parse_body(event)
            if (not isinstance(body, dict) or
                    set(body) not in ({"component_id", "target_version"},
                                      {"component_id", "target_version", "drafts"}) or
                    not isinstance(body["component_id"], str)):
                raise ValueError("Contrato de simulación inválido")
            inventory, revision = _read_inventory(ddb, table_name, pk)
            if inventory is None:
                return _error(404, "NOT_FOUND", "Componente no encontrado")
            if body["component_id"] not in {x["id"] for x in inventory["components"]}:
                return _error(404, "NOT_FOUND", "Componente no encontrado")
            rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
            target = next(x for x in inventory["components"] if x["id"] == body["component_id"])
            scenario, changes = prepare_scenario(inventory, body["component_id"], body.get("drafts"))
            if target["name"] == "WP Mail SMTP":
                result = assess_smtp_update(scenario, target, body["target_version"], current_smtp_release())
            else:
                result = simulate_version_change(
                    scenario, body["component_id"], body["target_version"], rules
                )
            result["scenario_changes"] = changes
            result["target_name"] = target["name"]
            for change in changes:
                changed = next(item for item in scenario["components"] if item["id"] == change["component_id"])
                if changed.get("product_key") == "php":
                    if change["target_version"] not in {item["version"] for item in current_php_releases()["releases"]}:
                        raise ValueError("Versión PHP no publicada")
                elif changed["name"] != "Botones":
                    result["unknowns"].append({"component_id": changed["id"],
                        "reason": "La versión propuesta de " + changed["name"] + " necesita comprobarse con su fabricante."})
            if result["unknowns"] and result["result"] == "no_known_conflicts":
                result["result"] = "unknown"
            if target.get("product_key") == "php":
                catalog = current_php_releases()
                if body["target_version"] not in {item["version"] for item in catalog["releases"]}:
                    raise ValueError("Versión no incluida en la lista oficial")
                result["target_version_available"] = "verified"
                result["version_source"] = {"url": catalog["source_url"], "consulted_on": catalog["consulted_on"]}
            elif target.get("product_key") == "moodle":
                catalog = current_moodle_releases()
                release = next((item for item in catalog["releases"]
                                if item["version"] == body["target_version"]), None)
                if release is None:
                    raise ValueError("Versión no incluida en la lista oficial")
                result["target_version_available"] = "verified"
                result["version_source"] = {"url": release["source_url"], "consulted_on": catalog["consulted_on"]}
            if target.get("product_key") == "moodle" and body["target_version"].startswith("4.5."):
                result["action_report"] = build_action_report(
                    inventory, current_php_releases(), current_moodle_releases(), body["component_id"],
                    include_ai=target.get("product_key") == "moodle" and body["target_version"].startswith("4.5."))
            elif target.get("product_key") == "moodle" and body["target_version"].startswith("4.1."):
                result["action_report"] = build_intermediate_report(
                    inventory, body["component_id"], body["target_version"])
            if changes:
                result["action_report"] = build_combination_report(
                    inventory, body["component_id"], body["target_version"], changes)
            add_scope(result, inventory, body["component_id"])
        except OverflowError:
            return _error(413, "TOO_LARGE", "Solicitud demasiado grande")
        except (ValueError, TypeError, UnicodeError, RecursionError, base64.binascii.Error):
            return _error(422, "INVALID_SIMULATION", "Solicitud de simulación inválida")
        except OSError:
            return _error(503, "SOURCE_UNAVAILABLE", "No se pudo consultar php.net")
        return _json_response(200, {"inventory_revision": revision, **result})

    if route == "POST /v1/research":
        try:
            body = _parse_body(event)
            if (not isinstance(body, dict) or set(body) != {
                    "component_id", "target_version", "source_url", "source_text"} or
                    not isinstance(body["component_id"], str)):
                raise ValueError("Solicitud de investigación inválida")
            inventory, _ = _read_inventory(ddb, table_name, pk)
            if inventory is None:
                return _error(404, "NOT_FOUND", "Componente no encontrado")
            component = next((x for x in inventory["components"] if x["id"] == body["component_id"]), None)
            if component is None:
                return _error(404, "NOT_FOUND", "Componente no encontrado")
            catalog = current_moodle_releases()
            if body["target_version"] not in {x["version"] for x in catalog["releases"]}:
                raise ValueError("Versión de Moodle no publicada")
            validate_research_input(component, body["target_version"], body["source_url"], body["source_text"])
        except OverflowError:
            return _error(413, "TOO_LARGE", "Solicitud demasiado grande")
        except (ValueError, TypeError, UnicodeError, RecursionError, base64.binascii.Error):
            return _error(422, "INVALID_RESEARCH", "Revisa el componente y el fragmento público")
        except OSError:
            return _error(503, "SOURCE_UNAVAILABLE", "No se pudo consultar Moodle")
        today = datetime.now(timezone.utc).date()
        try:
            ddb.update_item(
                TableName=table_name,
                Key={"PK": {"S": pk}, "SK": {"S": "RESEARCH#" + today.isoformat()}},
                UpdateExpression="ADD uses :one SET expires_at = :expiry",
                ConditionExpression="attribute_not_exists(uses) OR uses < :limit",
                ExpressionAttributeValues={":one": {"N": "1"}, ":limit": {"N": "3"},
                                           ":expiry": {"N": str(int(datetime.now(timezone.utc).timestamp()) + 172800)}},
            )
        except Exception as exc:
            if getattr(exc, "response", {}).get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return _error(429, "DAILY_LIMIT", "Hoy ya usaste las tres investigaciones disponibles")
            raise
        try:
            if bedrock is None:
                import boto3
                bedrock = boto3.client("bedrock-runtime")
            result = research_document(bedrock, component, body["target_version"],
                                       body["source_url"], body["source_text"])
        except Exception:
            return _error(502, "RESEARCH_UNAVAILABLE", "No se pudo completar la investigación")
        return _json_response(200, result)

    return _error(404, "NOT_FOUND", "Ruta no encontrada")


def handler(event, context):
    import boto3

    try:
        return handle_request(
            event,
            boto3.client("dynamodb"),
            os.environ["TABLE_NAME"],
            {os.environ["APP_CLIENT_ID"], os.environ["BROWSER_CLIENT_ID"]},
        )
    except Exception:
        # No registrar solicitudes, tokens ni datos del inventario.
        print("WayAhead API: internal error")
        return _error(500, "INTERNAL_ERROR", "Error interno")
