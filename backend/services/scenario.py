"""Prepara combinaciones de versiones sin modificar el inventario guardado."""

from copy import deepcopy

from backend.models.versions import version_branch
from backend.services.simulation import simulate_version_change


def prepare_scenario(inventory, component_id, drafts):
    """Aplica cambios de prueba de un mismo servidor en una copia."""
    if drafts is None:
        return inventory, []
    if not isinstance(drafts, list) or len(drafts) > 8:
        raise ValueError("Demasiados cambios de prueba")
    components = {item["id"]: item for item in inventory["components"]}
    target = components.get(component_id)
    if target is None:
        raise ValueError("Componente inexistente")
    copy = deepcopy(inventory)
    copied = {item["id"]: item for item in copy["components"]}
    seen = set()
    changes = []
    for draft in drafts:
        if not isinstance(draft, dict) or set(draft) not in ({"component_id", "version"},
                                                              {"component_id", "version", "internal_version"}):
            raise ValueError("Cambio de prueba inválido")
        item_id, version = draft["component_id"], draft["version"]
        item = components.get(item_id)
        if (not isinstance(item_id, str) or item_id in seen or item_id == component_id or
                item is None or item["server_id"] != target["server_id"] or
                not isinstance(version, str) or not 1 <= len(version) <= 64 or
                any(ord(char) < 32 for char in version)):
            raise ValueError("Cambio de prueba inválido")
        internal = draft.get("internal_version")
        if internal is not None and (item["name"] != "Botones" or
                                     (version, internal) != ("4.5", "2025110405")):
            raise ValueError("Versión interna inválida")
        if item["name"] == "Botones" and version != item["version"] and internal is None:
            raise ValueError("Indica la edición documentada de Botones")
        if item.get("product_key") is not None:
            version_branch(version)
        seen.add(item_id)
        if version == item["version"] and internal is None:
            continue
        copied[item_id]["version"] = version
        if internal is not None:
            copied[item_id]["internal_version"] = internal
        changes.append({"component_id": item_id, "name": item["name"],
                        "current_version": item["version"], "target_version": version})
    return copy, changes


def review_selection(result, scenario, target, changes, rules):
    """Comprueba dependencias compartidas y el alcance del sistema operativo."""
    final = deepcopy(scenario)
    items = {item["id"]: item for item in final["components"]}
    items[target["id"]]["version"] = result["target_version"]
    selected = [items[target["id"]]] + [items[c["component_id"]] for c in changes]
    affected = set(result["affected_system_ids"])
    checked = {b.get("dependency_id") for b in result["blockers"]}
    for item in selected:
        affected.update(item["system_ids"])
        if item.get("component_type") == "os":
            systems = [app for app in final["systems"] if app["server_id"] == item["server_id"]]
            affected.update(app["id"] for app in systems)
            if item["id"] == target["id"]:
                result["unknowns"] = []
            for app in systems:
                services = [c["name"] + " " + c["version"] for c in items.values()
                            if app["id"] in c["system_ids"] and c.get("component_type") in ("database", "runtime")]
                detail = (" Comprueba que puedas instalar " + " y ".join(services) +
                          " con sus extensiones. Verifica que la aplicación pueda leer y guardar datos."
                          if services else " Comprueba el inicio de sesión y los registros de la aplicación.")
                result["unknowns"].append({"component_id": item["id"], "reason":
                    app["alias"] + " comparte este servidor. Prepara una copia con "
                    + item["name"] + " " + item["version"] + "." + detail})
            continue
        if item["id"] == target["id"]:
            continue
        extra = simulate_version_change(final, item["id"], item["version"], rules)
        affected.update(extra["affected_system_ids"])
        for issue in extra["blockers"]:
            dep = issue.get("dependency_id")
            if not dep or dep not in checked:
                result["blockers"].append(issue)
                checked.add(dep)
        if item.get("product_key") == "php":
            for issue in extra["unknowns"]:
                if issue["component_id"] not in {u["component_id"] for u in result["unknowns"]}:
                    result["unknowns"].append(issue)
        elif any(row["component_id"] == item["id"] for row in result.get("compatibility", [])):
            continue
        elif item["name"] != "Botones" or target.get("product_key") != "moodle":
            result["unknowns"].append({"component_id": item["id"], "reason":
                "Confirma con el proveedor los requisitos de " + item["name"] + " " + item["version"] + "."})
    result["affected_system_ids"] = sorted(affected)
    if result["blockers"]:
        result["result"] = "blocked"
    elif result["unknowns"]:
        result["result"] = "unknown"
