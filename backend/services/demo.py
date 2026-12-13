"""Usa únicamente el inventario autorizado para la demo pública."""
import json
from copy import deepcopy
from pathlib import Path

from backend.services.simulation import simulate_version_change

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = json.loads((ROOT / "data/samples/demo_infra.json").read_text(encoding="utf-8"))
RULES = json.loads((ROOT / "data/catalogs/compatibility.json").read_text(encoding="utf-8"))

def get_demo_inventory():
    """Devuelve una copia del ejemplo de demostración."""
    return deepcopy(INVENTORY)

def simulate_demo(component_id, target_version):
    """Calcula el impacto de un cambio sin guardar datos."""
    if not isinstance(component_id, str) or component_id not in {item["id"] for item in INVENTORY["components"]}:
        raise ValueError("Componente inexistente")
    if not isinstance(target_version, str) or not target_version or len(target_version) > 64:
        raise ValueError("Versión inválida")
    return simulate_version_change(INVENTORY, component_id, target_version, RULES)
