"""Consulta WP Mail SMTP en WordPress.org y evalúa su actualización."""
import json
import re
import time
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

API_URL = "https://api.wordpress.org/plugins/info/1.2/?action=plugin_information&request%5Bslug%5D=wp-mail-smtp"
SOURCE_URL = "https://wordpress.org/plugins/wp-mail-smtp/"
MAX_BYTES = 150_000
VERSION = re.compile(r"[0-9]+(?:\.[0-9]+){1,2}")
_cached = None
_cached_at = 0

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None

def _parts(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError("Versión de WordPress inválida")
    return tuple(int(part) for part in value.split("."))

def _at_least(current, minimum):
    a, b = _parts(current), _parts(minimum)
    size = max(len(a), len(b))
    return a + (0,) * (size - len(a)) >= b + (0,) * (size - len(b))

def normalize_plugin_release(value, consulted_on):
    """Conserva solo los datos necesarios de la ficha oficial."""
    if not isinstance(value, dict) or value.get("slug") != "wp-mail-smtp":
        raise ValueError("Ficha de plugin inválida")
    fields = {key: value.get(key) for key in ("version", "requires", "tested", "requires_php")}
    for field in fields.values():
        _parts(field)
    return {"slug": "wp-mail-smtp", "name": "WP Mail SMTP", **fields,
            "source_url": SOURCE_URL, "consulted_on": consulted_on.isoformat()}

def current_smtp_release():
    """Consulta la ficha fija; nunca recibe una URL del inventario."""
    global _cached, _cached_at
    now = time.monotonic()
    if _cached is None or now - _cached_at > 3600:
        request = Request(API_URL, headers={"Accept": "application/json", "User-Agent": "WayAhead/0.1"})
        with build_opener(NoRedirect).open(request, timeout=4) as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise OSError("Respuesta inesperada de WordPress.org")
            body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise OSError("Ficha de plugin demasiado grande")
        try:
            catalog = normalize_plugin_release(json.loads(body), datetime.now(timezone.utc).date())
        except (ValueError, TypeError, UnicodeError) as exc:
            raise OSError("Ficha de plugin inválida") from exc
        _cached, _cached_at = catalog, now
    return _cached

def assess_smtp_update(inventory, component, target_version, release):
    """Revisa requisitos publicados y limita el resultado a la aplicación del plugin."""
    if (component.get("name") != "WP Mail SMTP" or component.get("component_type") != "plugin" or
            target_version != release["version"] or not _at_least(target_version, component["version"])):
        raise ValueError("Actualización de SMTP inválida")
    linked = set(component["system_ids"])
    peers = [item for item in inventory["components"] if
             item["server_id"] == component["server_id"] and linked.intersection(item["system_ids"])]
    wordpress = next((item for item in peers if item.get("product_key") == "wordpress"), None)
    php = next((item for item in peers if item.get("product_key") == "php"), None)
    blockers = []
    unknowns = []
    for item, label, minimum in ((wordpress, "WordPress", release["requires"]),
                                 (php, "PHP", release["requires_php"])):
        if item is None:
            unknowns.append({"component_id": component["id"],
                             "reason": "Falta " + label + " en esta aplicación; no se puede comprobar el requisito.",
                             "reference": SOURCE_URL})
        elif not _at_least(item["version"], minimum):
            blockers.append({"component_id": item["id"],
                             "reason": ("WP Mail SMTP " + target_version + " requiere " + label + " "
                                        + minimum + " o posterior; aquí figura " + item["version"] + "."),
                             "reference": SOURCE_URL, "provenance": "official"})
    if wordpress and not _at_least(release["tested"], wordpress["version"]):
        unknowns.append({"component_id": wordpress["id"],
                         "reason": ("El autor declara pruebas hasta WordPress " + release["tested"]
                                    + "; esta instalación tiene " + wordpress["version"] + "."),
                         "reference": SOURCE_URL})
    result = "blocked" if blockers else "unknown" if unknowns else "no_known_conflicts"
    return {
        "component_id": component["id"], "current_version": component["version"],
        "target_version": target_version, "target_version_available": "verified",
        "result": result, "related_components": [],
        "affected_system_ids": sorted(linked), "blockers": blockers, "unknowns": unknowns,
        "actions": [
            {"title": "Guardar una copia", "detail": "Respaldar archivos y base de datos de esta aplicación y comprobar que la copia se puede restaurar.",
             "source_url": "https://developer.wordpress.org/advanced-administration/security/backup/",
             "source_label": "Cómo hacer el respaldo"},
            {"title": "Actualizar WP Mail SMTP", "detail": ("La ficha oficial publica " + target_version
                + ". Los requisitos indicados son WordPress " + release["requires"] + "+ y PHP "
                + release["requires_php"] + "+. Actualiza primero en una copia de prueba."),
             "source_url": SOURCE_URL},
            {"title": "Probar el correo", "detail": "Enviar un mensaje de prueba y comprobar formularios, avisos de compra y registro de errores."},
        ],
        "version_source": {"url": SOURCE_URL, "consulted_on": release["consulted_on"]},
        "inventory_modified": False,
    }
