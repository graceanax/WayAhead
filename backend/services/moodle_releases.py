"""Consulta la última publicación de Moodle 4.5 LTS."""
import re
import time
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

SOURCE_URL = "https://download.moodle.org/releases/security/"
MAX_BYTES = 300_000
VERSION = re.compile(r"Moodle 4\.5\.(\d{1,3})(?![\d+])")
_cached = None
_cached_at = 0

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None

def normalize_moodle_releases(html, consulted_on):
    """Extrae la versión formal 4.5 más reciente de la página oficial."""
    if not isinstance(html, str) or len(html) > MAX_BYTES:
        raise ValueError("Página de Moodle inválida")
    patches = [int(value) for value in VERSION.findall(html)]
    if not patches:
        raise ValueError("No se encontró Moodle 4.5 LTS")
    version = "4.5." + str(max(patches))
    return {"product_key": "moodle", "source_url": SOURCE_URL,
            "consulted_on": consulted_on.isoformat(),
            "releases": [{"version": version, "branch": "4.5"}]}

def current_moodle_releases():
    """Devuelve la última versión formal verificada en Moodle."""
    global _cached, _cached_at
    now = time.monotonic()
    if _cached is None or now - _cached_at > 3600:
        request = Request(SOURCE_URL, headers={"Accept": "text/html", "User-Agent": "WayAhead/0.1"})
        with build_opener(NoRedirect).open(request, timeout=4) as response:
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise OSError("Respuesta inesperada de Moodle")
            body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise OSError("Respuesta de Moodle demasiado grande")
        try:
            catalog = normalize_moodle_releases(body.decode("utf-8"), datetime.now(timezone.utc).date())
        except (ValueError, UnicodeError) as exc:
            raise OSError("Página de Moodle inválida") from exc
        _cached, _cached_at = catalog, now
    return _cached
