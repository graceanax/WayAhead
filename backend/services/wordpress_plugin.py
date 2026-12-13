"""Consulta versiones estables y requisitos publicados en WordPress.org."""
from concurrent.futures import ThreadPoolExecutor
import json
import re
import time
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

PLUGINS = {"woocommerce": "WooCommerce", "elementor": "Elementor",
           "wordfence": "Wordfence", "wp-mail-smtp": "WP Mail SMTP"}
CORE_URL = "https://api.wordpress.org/core/version-check/1.7/"
PLUGIN_URL = "https://api.wordpress.org/plugins/info/1.2/?action=plugin_information&request%5Bslug%5D="
MAX_BYTES = 150_000
VERSION = re.compile(r"[0-9]+(?:\.[0-9]+){1,2}")
_cached = {}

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

def normalize_plugin_release(value, consulted_on, slug="wp-mail-smtp"):
    if slug not in PLUGINS or not isinstance(value, dict) or value.get("slug") != slug:
        raise ValueError("Ficha de plugin inválida")
    fields = {key: value.get(key) for key in ("version", "requires", "tested", "requires_php")}
    for field in fields.values():
        _parts(field)
    return {"slug": slug, "name": PLUGINS[slug], **fields,
            "source_url": "https://wordpress.org/plugins/" + slug + "/",
            "consulted_on": consulted_on.isoformat()}


def normalize_core_release(value, consulted_on):
    for offer in value.get("offers", []):
        if offer.get("response") != "upgrade":
            continue
        _parts(offer.get("current"))
        _parts(offer.get("php_version"))
        return {"slug": "wordpress", "name": "WordPress", "version": offer["current"],
                "requires_php": offer["php_version"], "consulted_on": consulted_on.isoformat(),
                "source_url": "https://wordpress.org/download/releases/"}
    raise ValueError("No se encontró la versión estable")


def _release(slug):
    if slug not in PLUGINS and slug != "wordpress":
        raise ValueError("Producto desconocido")
    now = time.monotonic()
    if slug in _cached and now - _cached[slug][0] < 3600:
        return _cached[slug][1]
    url = CORE_URL if slug == "wordpress" else PLUGIN_URL + slug + "&request%5Bfields%5D%5Bsections%5D=0"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "WayAhead/0.1"})
    with build_opener(NoRedirect).open(request, timeout=4) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise OSError("Respuesta inesperada de WordPress.org")
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise OSError("Ficha demasiado grande")
    try:
        data = json.loads(body)
        today = datetime.now(timezone.utc).date()
        release = (normalize_core_release(data, today) if slug == "wordpress"
                   else normalize_plugin_release(data, today, slug))
    except (ValueError, TypeError, AttributeError, UnicodeError) as exc:
        raise OSError("Ficha inválida de WordPress.org") from exc
    _cached[slug] = now, release
    return release


def current_smtp_release():
    return _release("wp-mail-smtp")


def wordpress_catalog():
    """Una fuente caída no impide usar las demás fichas."""
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(_release, slug) for slug in ("wordpress", *PLUGINS)]
        releases = []
        for job in jobs:
            try:
                releases.append(job.result())
            except OSError:
                continue
    return {"releases": releases}


# Ficha archivada de la versión instalada del ejemplo, consultada el 13/12/2026.
ARCHIVE = {("WP Mail SMTP", "4.10.0"): {
    "version": "4.10.0", "requires": "5.5", "requires_php": "7.4", "tested": "7.1",
    "source_url": "https://plugins.svn.wordpress.org/wp-mail-smtp/tags/4.10.0/readme.txt",
    "consulted_on": "2026-12-13",
}}
SMOKE_TESTS = {
    "WooCommerce": "En la copia, añade un producto al carrito, simula un pago de prueba y verifica el pedido y el descuento de stock.",
    "Elementor": "Edita una página en la copia, guárdala y compara su diseño en móvil y escritorio.",
    "Wordfence": "En la copia, prueba el inicio de sesión y revisa los avisos del plugin.",
    "WP Mail SMTP": "Envía un correo de prueba a un buzón de ensayo y verifica que llegue el aviso de un pedido.",
    "WordPress": "En una copia, inicia sesión, guarda una entrada y comprueba que cargue la portada.",
}


def _tested(tested, version):
    # Un campo de dos partes declara la rama, no únicamente su parche .0.
    return _at_least(tested, version) or (len(_parts(tested)) == 2 and _parts(version)[:2] == _parts(tested))


def _check(item, version, release, core_version, php_version, latest=None):
    name = item["name"]
    row = {"component_id": item["id"], "name": name, "version": version,
           "status": "pass", "requirements": [], "action": SMOKE_TESTS.get(name, SMOKE_TESTS["WordPress"])}
    if not release:
        row.update(status="unknown", action="Sin ficha para esta versión. " + row["action"])
        if latest:
            row["reference"] = latest["source_url"]
            row["requirements"].append("Ficha disponible para " + latest["version"])
        return row
    row["reference"] = release["source_url"]
    remedies = []
    for product, actual, minimum in (("WordPress", core_version, release.get("requires")),
                                     ("PHP", php_version, release["requires_php"])):
        if not minimum:
            continue
        row["requirements"].append(product + " ≥ " + minimum + " · escenario " + (actual or "sin registrar"))
        if not actual:
            if row["status"] != "blocked":
                row["status"] = "unknown"
            remedies.append("Falta " + product + ". Registra su versión para evaluar el requisito.")
        elif not _at_least(actual, minimum):
            row["status"] = "blocked"
            remedies.append("Requiere " + product + " " + minimum + " o posterior. Prueba otra versión de " + product + ".")
    if release.get("tested"):
        row["requirements"].append("Probado hasta WP " + release["tested"])
        if core_version and not _tested(release["tested"], core_version):
            if row["status"] != "blocked":
                row["status"] = "untested"
            remedies.append("El autor declara pruebas hasta WordPress " + release["tested"] +
                            ". La versión " + core_version + " queda fuera de ese rango.")
            if (latest and _tested(latest["tested"], core_version) and _at_least(core_version, latest["requires"])
                    and php_version and _at_least(php_version, latest["requires_php"])):
                remedies.append("Prueba " + name + " " + latest["version"] + " junto con WordPress " +
                                core_version + ". Esa edición declara pruebas hasta " + latest["tested"] + ".")
                row["alternative"] = latest["source_url"]
            elif name == "WooCommerce":
                remedies.append("Si no puedes ensayar la compra completa, aplaza el cambio de WordPress.")
    row["action"] = " ".join(remedies + [row["action"]])
    return row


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
    row = _check(component, target_version, release, wordpress and wordpress["version"], php and php["version"])
    issue = {"component_id": component["id"], "reason": row["action"], "reference": release["source_url"]}
    blockers = [issue] if row["status"] == "blocked" else []
    unknowns = [issue] if row["status"] in ("unknown", "untested") else []
    result = "blocked" if blockers else "unknown" if unknowns else "no_known_conflicts"
    return {
        "component_id": component["id"], "current_version": component["version"],
        "target_version": target_version, "target_version_available": "verified",
        "result": result, "related_components": [], "compatibility": [row],
        "affected_system_ids": sorted(linked), "blockers": blockers, "unknowns": unknowns,
        "actions": [
            {"title": "Guardar una copia", "detail": "Respaldar archivos y base de datos de esta aplicación y comprobar que la copia se puede restaurar.",
             "source_url": "https://developer.wordpress.org/advanced-administration/security/backup/",
             "source_label": "Cómo hacer el respaldo"},
            {"title": "Actualizar WP Mail SMTP", "detail": ("La ficha oficial publica " + target_version
                + ". Los requisitos indicados son WordPress " + release["requires"] + "+ y PHP "
                + release["requires_php"] + "+. Actualiza primero en una copia de prueba."),
             "source_url": release["source_url"]},
            {"title": "Probar el correo", "detail": "Enviar un mensaje de prueba y comprobar formularios, avisos de compra y registro de errores."},
        ],
        "version_source": {"url": release["source_url"], "consulted_on": release["consulted_on"]},
        "inventory_modified": False,
    }


def review_wordpress(result, scenario, target, changes):
    """Contrasta la selección final solo con fichas de la misma versión."""
    versions = {change["component_id"]: change["target_version"] for change in changes}
    versions[target["id"]] = result["target_version"]
    plugins = set(PLUGINS.values())
    selected = [item for item in scenario["components"] if item["id"] in versions]
    core_changed = any(item.get("product_key") == "wordpress" for item in selected)
    systems = set(target["system_ids"])
    peers = [item for item in scenario["components"] if item["server_id"] == target["server_id"]
             and systems.intersection(item["system_ids"])]
    core = next((c for c in peers if c.get("product_key") == "wordpress"), None)
    php = next((c for c in peers if c.get("product_key") == "php"), None)

    def version(item):
        return versions.get(item["id"], item["version"])

    php_changed = php is not None and php["id"] in versions
    if not core_changed and not (php_changed and core) and not any(
            item["name"] in plugins - {"WP Mail SMTP"} for item in selected):
        return
    catalog = {entry["name"]: entry for entry in wordpress_catalog()["releases"]}
    rows = result.setdefault("compatibility", [])
    for item in peers:
        name = "WordPress" if item is core else item["name"]
        if not (item is core or (item.get("component_type") == "plugin" and name in plugins)):
            continue
        if not core_changed and not php_changed and item["id"] not in versions:
            continue
        if any(row["component_id"] == item["id"] for row in rows):
            continue
        latest = catalog.get(name)
        release = latest if latest and latest["version"] == version(item) else ARCHIVE.get((name, version(item)))
        row = _check(item, version(item), release, core and version(core), php and version(php), latest)
        rows.append(row)
        result["unknowns"] = [u for u in result["unknowns"] if u["component_id"] != item["id"]]
        if release and item["id"] == target["id"]:
            result["target_version_available"] = "verified"
            result["version_source"] = {"url": release["source_url"], "consulted_on": release["consulted_on"]}
        if row["status"] != "pass":
            issue = {"component_id": item["id"], "reason": name + " " + version(item) + ". " + row["action"],
                     "reference": row.get("reference")}
            result["blockers" if row["status"] == "blocked" else "unknowns"].append(issue)
    result["result"] = ("blocked" if result["blockers"] else "unknown" if result["unknowns"]
                        else "no_known_conflicts")
    if target.get("product_key") == "wordpress" and not changes:
        result["actions"] = [result["actions"][0],
            {"title": "Ensayar la actualización de WordPress en la copia",
             "detail": "Conserva las versiones seleccionadas. Prueba primero las filas marcadas para revisión y registra cualquier error."},
            {"title": "Validar la tienda antes de publicar",
             "detail": "Comprueba acceso, catálogo, carrito, pago de prueba y correo. Si falla una operación, conserva la instalación actual y repite la prueba con otra combinación."}]
