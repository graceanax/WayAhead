"""Consulta versiones formales actuales e intermedias de Moodle."""
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

SOURCE_URL = "https://moodledev.io/general/releases"
PAGE_BRANCHES = {
    "https://download.moodle.org/releases/latest/": ("5.3",),
    "https://download.moodle.org/releases/supported/": ("5.2", "5.1"),
    "https://download.moodle.org/releases/security/": ("4.5",),
    SOURCE_URL: ("5.0", "4.4", "4.3", "4.2", "4.1"),
}
MAX_BYTES = 300_000
VERSION = re.compile(r"Moodle (5\.3|5\.2|5\.1|5\.0|4\.5|4\.4|4\.3|4\.2|4\.1)\.(\d{1,3})(?![\d+])")
_cached = None
_cached_at = 0

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None

def normalize_moodle_releases(pages, consulted_on):
    """Elige la última versión formal de cada serie en las páginas oficiales."""
    if not isinstance(pages, dict) or set(pages) != set(PAGE_BRANCHES):
        raise ValueError("Páginas de Moodle incompletas")
    releases = []
    for url, branches in PAGE_BRANCHES.items():
        html = pages[url]
        if not isinstance(html, str) or len(html) > MAX_BYTES:
            raise ValueError("Página de Moodle inválida")
        matches = VERSION.findall(html)
        for branch in branches:
            patches = [int(patch) for found_branch, patch in matches if found_branch == branch]
            if not patches:
                raise ValueError("No se encontró Moodle " + branch)
            releases.append({"version": branch + "." + str(max(patches)),
                             "branch": branch, "source_url": url,
                             "status": "legacy" if url == SOURCE_URL else "supported"})
    releases.sort(key=lambda item: tuple(int(part) for part in item["version"].split(".")), reverse=True)
    return {"product_key": "moodle", "source_url": SOURCE_URL,
            "consulted_on": consulted_on.isoformat(), "releases": releases}

def _read_page(url):
    request = Request(url, headers={"Accept": "text/html", "User-Agent": "WayAhead/0.1"})
    with build_opener(NoRedirect).open(request, timeout=4) as response:
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise OSError("Respuesta inesperada de Moodle")
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise OSError("Respuesta de Moodle demasiado grande")
    return body.decode("utf-8")

def current_moodle_releases():
    """Devuelve la última versión formal publicada por cada rama ofrecida."""
    global _cached, _cached_at
    now = time.monotonic()
    if _cached is None or now - _cached_at > 3600:
        with ThreadPoolExecutor(max_workers=4) as pool:
            pages = dict(zip(PAGE_BRANCHES, pool.map(_read_page, PAGE_BRANCHES)))
        try:
            catalog = normalize_moodle_releases(pages, datetime.now(timezone.utc).date())
        except (ValueError, UnicodeError) as exc:
            raise OSError("Página de Moodle inválida") from exc
        _cached, _cached_at = catalog, now
    return _cached
