"""Ejecuta una demostración con datos ficticios de WayAhead."""

import json
from datetime import date
from pathlib import Path

from backend.services.simulation import simulate_version_change
from backend.services.support import evaluate_support


ROOT = Path(__file__).resolve().parents[1]
inventory = json.loads((ROOT / "data/samples/moodle_php.json").read_text(encoding="utf-8"))
rules = json.loads((ROOT / "data/catalogs/compatibility.json").read_text(encoding="utf-8"))
support_catalog = json.loads((ROOT / "data/catalogs/php_support.json").read_text(encoding="utf-8"))
support = evaluate_support("php", "8.2.36", support_catalog, date(2026, 12, 12))
result = simulate_version_change(inventory, "php-demo", "8.4.0", rules)

print("Ejemplo ficticio. Evaluación con fecha 2026-12-12.")
support_labels = {
    "supported": "vigente", "near_end": "próximo fin",
    "ended": "finalizado", "unknown": "desconocido",
}
phase_labels = {
    "active": "soporte activo", "security_only": "solo correcciones de seguridad",
    "ended": "sin soporte",
}
print("Soporte: PHP 8.2.36 →", support_labels[support["status"]],
      "(" + phase_labels[support["phase"]] + ")")
print("Fin de soporte de seguridad:", support["security_until"])
print("Fuente:", support["source"]["url"])
print("Simulación: PHP", result["current_version"], "→", result["target_version"])
print("Resultado: bloqueo conocido" if result["result"] == "blocked" else "Resultado: requiere revisión")
for blocker in result["blockers"]:
    print("Bloqueo:", blocker["reason"])
    print("Fuente:", blocker["reference"])
for unknown in result["unknowns"]:
    print("Por revisar:", unknown["component_id"], "—", unknown["reason"])
print("Inventario modificado:", "sí" if result["inventory_modified"] else "no")
