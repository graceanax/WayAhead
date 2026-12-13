"""Relaciona el inventario con el catálogo local de soporte."""

from datetime import date

from backend.services.support import evaluate_support

EDUMY_SOURCE = "https://trovelearning.com/faqs"
BOOST_SOURCE = "https://docs.moodle.org/503/en/Boost_theme"

def build_support_alerts(inventory, catalog, as_of):
    """Muestra avisos y límites de cobertura sin modificar el inventario."""
    if type(as_of) is not date:
        raise ValueError("Fecha de evaluación inválida")
    alerts = []
    for component in inventory["components"]:
        product_key = component["product_key"]
        if product_key is None:
            finding = {
                "status": "unknown",
                "reason": "No hay datos de soporte para este componente",
                "source": None,
            }
            if component["name"] == "Edumy":
                finding = {
                    "status": "unknown",
                    "reason": ("El proveedor sigue ofreciendo soporte y actualizaciones por suscripción, "
                               "pero no hay confirmación de que Edumy " + component["version"]
                               + " funcione con una versión nueva de Moodle. Pide una versión compatible; "
                               "si no existe, prueba el tema estándar Boost en una copia."),
                    "source": {"url": EDUMY_SOURCE, "consulted_on": "2026-12-13",
                               "alternative_url": BOOST_SOURCE},
                }
        else:
            finding = evaluate_support(
                product_key, component["version"], catalog, as_of
            )
        alerts.append({
            "component_id": component["id"],
            "component_name": component["name"],
            "server_id": component["server_id"],
            "system_ids": component["system_ids"],
            "version": component["version"],
            "status": finding["status"],
            "phase": finding.get("phase"),
            "reason": finding["reason"],
            "security_until": finding.get("security_until"),
            "source": finding["source"],
        })
    priority = {"ended": 0, "near_end": 1, "unknown": 2, "supported": 3}
    alerts.sort(key=lambda item: (priority[item["status"]], item["component_name"]))
    return {"as_of": as_of.isoformat(), "alerts": alerts}
