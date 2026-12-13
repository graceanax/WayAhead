"""Atiende la demo pública sin consultar datos privados."""
import base64
import json

from backend.services.demo import get_demo_inventory, RULES
from backend.services.simulation import simulate_version_change
from backend.services.scenario import prepare_scenario
from backend.services.php_releases import current_php_releases
from backend.services.moodle_releases import current_moodle_releases
from backend.services.action_report import build_action_report, build_intermediate_report, build_combination_report
from backend.services.simulation import add_scope
from backend.services.wordpress_plugin import assess_smtp_update, current_smtp_release

MAX_BODY_BYTES = 4096
HEADERS = {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
}

def _response(status, value):
    return {
        "statusCode": status,
        "headers": HEADERS,
        "body": json.dumps(value, ensure_ascii=False, separators=(",", ":")),
    }

def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Campo duplicado")
        result[key] = value
    return result

def _body(event):
    raw = event.get("body")
    if not isinstance(raw, str):
        raise ValueError("Falta el cuerpo")
    encoded = base64.b64decode(raw, validate=True) if event.get("isBase64Encoded") else raw.encode("utf-8")
    if len(encoded) > MAX_BODY_BYTES:
        raise ValueError("Solicitud demasiado grande")
    return json.loads(encoded.decode("utf-8"), object_pairs_hook=_unique_object)

def handle_request(event):
    route = event.get("routeKey")
    if route == "GET /demo/inventory":
        return _response(200, get_demo_inventory())
    if route == "GET /demo/versions":
        try:
            return _response(200, current_php_releases())
        except (ValueError, OSError, UnicodeError):
            return _response(503, {"error": "No se pudo consultar php.net"})
    if route == "GET /demo/moodle-versions":
        try:
            return _response(200, current_moodle_releases())
        except (ValueError, OSError, UnicodeError):
            return _response(503, {"error": "No se pudo consultar Moodle"})
    if route == "GET /demo/wp-mail-smtp-version":
        try:
            return _response(200, current_smtp_release())
        except (ValueError, OSError, UnicodeError):
            return _response(503, {"error": "No se pudo consultar WordPress.org"})
    if route == "POST /demo/simulate":
        try:
            data = _body(event)
            if (not isinstance(data, dict) or
                    set(data) not in ({"component_id", "target_version"},
                                      {"component_id", "target_version", "drafts"})):
                raise ValueError("Solicitud inválida")
            inventory = get_demo_inventory()
            target = next((item for item in inventory["components"]
                           if item["id"] == data["component_id"]), None)
            if target is None:
                raise ValueError("Componente inexistente")
            scenario, changes = prepare_scenario(inventory, data["component_id"], data.get("drafts"))
            if target["name"] == "WP Mail SMTP":
                result = assess_smtp_update(scenario, target, data["target_version"], current_smtp_release())
            else:
                result = simulate_version_change(scenario, data["component_id"], data["target_version"], RULES)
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
                if data["target_version"] not in {item["version"] for item in catalog["releases"]}:
                    raise ValueError("Versión no incluida en la lista oficial")
                result["target_version_available"] = "verified"
                result["version_source"] = {"url": catalog["source_url"], "consulted_on": catalog["consulted_on"]}
            elif target.get("product_key") == "moodle":
                catalog = current_moodle_releases()
                release = next((item for item in catalog["releases"]
                                if item["version"] == data["target_version"]), None)
                if release is None:
                    raise ValueError("Versión no incluida en la lista oficial")
                result["target_version_available"] = "verified"
                result["version_source"] = {"url": release["source_url"], "consulted_on": catalog["consulted_on"]}
            if target.get("product_key") == "moodle" and data["target_version"].startswith("4.5."):
                result["action_report"] = build_action_report(
                    inventory, current_php_releases(), current_moodle_releases(), data["component_id"],
                    include_ai=target.get("product_key") == "moodle" and data["target_version"].startswith("4.5."))
            elif target.get("product_key") == "moodle" and data["target_version"].startswith("4.1."):
                result["action_report"] = build_intermediate_report(
                    inventory, data["component_id"], data["target_version"])
            if changes:
                result["action_report"] = build_combination_report(
                    inventory, data["component_id"], data["target_version"], changes)
            add_scope(result, inventory, data["component_id"])
            return _response(200, result)
        except (ValueError, TypeError, UnicodeError, RecursionError, base64.binascii.Error):
            return _response(422, {"error": "Revisa el componente y la versión solicitada"})
        except OSError:
            return _response(503, {"error": "No se pudo consultar php.net"})
    return _response(404, {"error": "Ruta no encontrada"})

def handler(event, context):
    try:
        return handle_request(event)
    except Exception:
        print("WayAhead demo: error interno")
        return _response(500, {"error": "Error interno"})
