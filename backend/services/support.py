"""Consulta el estado de soporte de una versión de software."""

from datetime import date

from backend.models.versions import version_branch


def evaluate_support(product_key, version, catalog, as_of, near_end_days=90):
    """Evalúa el soporte con los datos del catálogo local."""
    if type(as_of) is not date:
        raise ValueError("Fecha de evaluación inválida")
    if not isinstance(near_end_days, int) or near_end_days < 0:
        raise ValueError("Umbral de aviso inválido")
    branch = version_branch(version)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("products"), list):
        raise ValueError("Catálogo de soporte inválido")

    matches = [item for item in catalog["products"] if item.get("product_key") == product_key]
    if len(matches) > 1:
        raise ValueError("Producto duplicado en el catálogo")
    if not matches:
        return {
            "product_key": product_key,
            "version": version,
            "status": "unknown",
            "reason": "No hay datos de soporte para este producto",
            "source": None,
        }

    product = matches[0]
    releases = product.get("releases")
    if not isinstance(releases, list):
        raise ValueError("Ciclos de soporte inválidos")
    cycles = [item for item in releases if item.get("branch") == branch]
    if len(cycles) > 1:
        raise ValueError("Ciclo duplicado en el catálogo")
    source = {
        "url": product.get("source_url"),
        "policy_url": product.get("policy_url"),
        "consulted_on": product.get("consulted_on"),
        "kind": product.get("source_kind", "snapshot"),
    }
    if not cycles:
        return {
            "product_key": product_key,
            "version": version,
            "status": "unknown",
            "reason": "No hay datos de soporte para esta rama",
            "source": source,
        }

    cycle = cycles[0]
    source["url"] = cycle.get("source_url", source["url"])
    try:
        active_until = date.fromisoformat(cycle["active_until"])
        security_until = date.fromisoformat(cycle["security_until"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Fechas de soporte inválidas") from exc
    if active_until > security_until:
        raise ValueError("Fechas de soporte inconsistentes")

    if as_of > security_until:
        status = "ended"
        phase = "ended"
        reason = "Terminó el soporte de seguridad de esta rama"
        if product_key == "php":
            source["policy_url"] = "https://www.php.net/eol.php"
    else:
        phase = "active" if as_of <= active_until else "security_only"
        days_left = (security_until - as_of).days
        status = "near_end" if days_left <= near_end_days else "supported"
        reason = (
            "El soporte de seguridad termina pronto"
            if status == "near_end" else
            "La rama tiene soporte activo" if phase == "active" else
            "La rama recibe solo correcciones de seguridad"
        )

    return {
        "product_key": product_key,
        "version": version,
        "branch": branch,
        "status": status,
        "phase": phase,
        "active_until": active_until.isoformat(),
        "security_until": security_until.isoformat(),
        "reason": reason,
        "source": source,
    }
