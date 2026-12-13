"""Consulta las versiones de PHP publicadas por php.net."""
import json
import re
import time
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

SOURCE_URL = "https://www.php.net/releases/?json&version=8&max=100"
SUPPORTED_URL = "https://www.php.net/releases/?json"
RELEASES_URL = "https://www.php.net/releases/"
VERSION = re.compile(r"^8\.[0-9]+\.[0-9]+$")
MAX_BYTES = 180_000
_cached = None
_cached_at = 0

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None

def normalize_php_releases(data, consulted_on, supported=None):
    """Conserva la última versión publicada de cada rama 8.x."""
    if not isinstance(data, dict) or not 1 <= len(data) <= 100:
        raise ValueError("Lista de versiones inválida")
    latest = {}
    for version, details in data.items():
        if not isinstance(version, str) or not VERSION.fullmatch(version):
            raise ValueError("Versión de PHP inválida")
        if not isinstance(details, dict) or not isinstance(details.get("date"), str):
            raise ValueError("Fecha de publicación inválida")
        try:
            published = datetime.strptime(details["date"], "%d %b %Y").date()
        except ValueError as exc:
            raise ValueError("Fecha de publicación inválida") from exc
        if published > consulted_on:
            raise ValueError("Publicación futura inválida")
        branch = ".".join(version.split(".")[:2])
        if branch not in latest or tuple(map(int, version.split("."))) > tuple(map(int, latest[branch]["version"].split("."))):
            latest[branch] = {"version": version, "branch": branch, "published_on": published.isoformat()}
    if supported is not None:
        if (not isinstance(supported, list) or not supported or
                not all(isinstance(branch, str) and re.fullmatch(r"8\.[0-9]+", branch) for branch in supported)):
            raise ValueError("Ramas con soporte inválidas")
        latest = {branch: release for branch, release in latest.items() if branch in supported}
    if not latest:
        raise ValueError("No se encontraron versiones")
    return {
        "product_key": "php", "source_url": RELEASES_URL,
        "consulted_on": consulted_on.isoformat(),
        "releases": sorted(latest.values(), key=lambda item: tuple(map(int, item["version"].split(".")))),
    }

def _fetch_json(url):
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "WayAhead/0.1"})
    with build_opener(NoRedirect).open(request, timeout=4) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError("Respuesta inesperada de php.net")
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Respuesta demasiado grande")
    return json.loads(body.decode("utf-8"))

def fetch_php_releases():
    """Descarga versiones y ramas con soporte del sitio oficial de PHP."""
    releases = _fetch_json(SOURCE_URL)
    summary = _fetch_json(SUPPORTED_URL)
    if not isinstance(summary, dict) or not isinstance(summary.get("8"), dict):
        raise ValueError("Resumen de soporte inválido")
    return releases, summary["8"].get("supported_versions")

def current_php_releases():
    """Entrega versiones verificadas al momento de la consulta."""
    global _cached, _cached_at
    now = time.monotonic()
    if _cached is None or now - _cached_at > 3600:
        try:
            releases, supported = fetch_php_releases()
            catalog = normalize_php_releases(releases, datetime.now(timezone.utc).date(), supported)
        except (ValueError, UnicodeError) as exc:
            raise OSError("Fuente oficial inválida") from exc
        _cached, _cached_at = catalog, now
    return _cached
