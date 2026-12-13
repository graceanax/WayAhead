"""Prepara combinaciones de versiones sin modificar el inventario guardado."""

from copy import deepcopy

from backend.models.versions import version_branch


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
