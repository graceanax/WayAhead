"""Valida el ciclo de soporte de PHP publicado por EndOfLife.date."""

import re
from datetime import date


FEED_URL = "https://endoflife.date/api/v1/products/php/"
POLICY_URL = "https://www.php.net/supported-versions.php"
BRANCH = re.compile(r"^[0-9]+\.[0-9]+$")


def normalize_php_feed(data, consulted_on):
    """Convierte una respuesta válida en un catálogo pequeño de soporte."""
    if type(consulted_on) is not date:
        raise ValueError("Fecha de consulta inválida")
    if (not isinstance(data, dict) or
            not str(data.get("schema_version", "")).startswith("1.") or
            not isinstance(data.get("result"), dict)):
        raise ValueError("Respuesta de fuente inválida")
    result = data["result"]
    if (result.get("name") != "php" or
            not isinstance(result.get("links"), dict) or
            result["links"].get("releasePolicy") != POLICY_URL):
        raise ValueError("Producto o política no esperados")
    raw_releases = result.get("releases")
    if not isinstance(raw_releases, list) or not 1 <= len(raw_releases) <= 60:
        raise ValueError("Ciclos de soporte inválidos")
    releases = []
    seen = set()
    for release in raw_releases:
        if not isinstance(release, dict):
            raise ValueError("Ciclo de soporte inválido")
        branch = release.get("name")
        if not isinstance(branch, str) or not BRANCH.fullmatch(branch) or branch in seen:
            raise ValueError("Rama de PHP inválida o duplicada")
        active_until = release.get("eoasFrom")
        security_until = release.get("eolFrom")
        try:
            active_date = date.fromisoformat(active_until)
            security_date = date.fromisoformat(security_until)
        except (TypeError, ValueError) as exc:
            raise ValueError("Fechas de soporte inválidas") from exc
        if active_date > security_date:
            raise ValueError("Fechas de soporte inconsistentes")
        seen.add(branch)
        releases.append({
            "branch": branch,
            "active_until": active_date.isoformat(),
            "security_until": security_date.isoformat(),
        })
    if "8.2" not in seen:
        raise ValueError("Falta la rama PHP del ejemplo")
    return {"products": [{
        "product_key": "php",
        "source_url": FEED_URL,
        "policy_url": POLICY_URL,
        "source_kind": "external_snapshot",
        "consulted_on": consulted_on.isoformat(),
        "releases": releases,
    }]}
