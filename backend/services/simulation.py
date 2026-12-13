"""Simula cambios de versión en las dependencias del inventario."""

from collections import defaultdict, deque
import re

from backend.models.versions import version_branch


BAD_VERSION_TEXT = re.compile(r"[<>\x00-\x1f\x7f]|^\s*[=+@-]")
EDUMY_DOCS = "https://demo.createdbycocoon.com/moodle/edumy/documentation/"


def _numeric_version_parts(value):
    version_branch(value)
    return tuple(int(part) for part in value.split("."))


def _version_at_least(version, minimum):
    current = _numeric_version_parts(version)
    required = _numeric_version_parts(minimum)
    size = max(len(current), len(required))
    return current + (0,) * (size - len(current)) >= required + (0,) * (size - len(required))


def _validate_inventory(inventory):
    if not isinstance(inventory, dict):
        raise ValueError("Inventario inválido")
    components = inventory.get("components")
    dependencies = inventory.get("dependencies")
    systems = inventory.get("systems")
    if not all(isinstance(x, list) for x in (components, dependencies, systems)):
        raise ValueError("Inventario incompleto")

    component_by_id = {}
    system_ids = set()
    for system in systems:
        if not isinstance(system, dict) or not isinstance(system.get("id"), str):
            raise ValueError("Sistema inválido")
        if system["id"] in system_ids:
            raise ValueError("Sistema duplicado")
        system_ids.add(system["id"])
    for component in components:
        if not isinstance(component, dict) or not isinstance(component.get("id"), str):
            raise ValueError("Componente inválido")
        component_id = component["id"]
        if component_id in component_by_id:
            raise ValueError("Componente duplicado")
        version = component.get("version")
        if (not isinstance(version, str) or not version or len(version) > 64 or
                BAD_VERSION_TEXT.search(version)):
            raise ValueError("Versión de componente inválida")
        if component.get("product_key") is not None:
            version_branch(version)
        linked_systems = component.get("system_ids")
        if not isinstance(linked_systems, list) or not all(
            isinstance(system_id, str) and system_id in system_ids
            for system_id in linked_systems
        ):
            raise ValueError("Sistema de componente inexistente")
        component_by_id[component_id] = component

    dependency_ids = set()
    for dependency in dependencies:
        if not isinstance(dependency, dict) or not isinstance(dependency.get("id"), str):
            raise ValueError("Dependencia inválida")
        if dependency["id"] in dependency_ids:
            raise ValueError("Dependencia duplicada")
        dependency_ids.add(dependency["id"])
        if (dependency.get("source_id") not in component_by_id or
                dependency.get("target_id") not in component_by_id):
            raise ValueError("Referencia de dependencia inexistente")
    return component_by_id


def simulate_version_change(inventory, component_id, target_version, rules):
    """Revisa los componentes afectados sin modificar el inventario.
    En una dependencia A -> B, A depende de B. Las reglas se aplican al
    producto y a la rama de versión indicados en el catálogo.
    """
    component_by_id = _validate_inventory(inventory)
    if component_id not in component_by_id:
        raise ValueError("Componente objetivo inexistente")
    if not isinstance(rules, list):
        raise ValueError("Catálogo de reglas inválido")
    if (not isinstance(target_version, str) or not target_version or
            len(target_version) > 64 or BAD_VERSION_TEXT.search(target_version)):
        raise ValueError("Versión objetivo inválida")
    target = component_by_id[component_id]
    target_branch = version_branch(target_version) if target.get("product_key") is not None else None

    dependents_by_target = defaultdict(list)
    for dependency in inventory["dependencies"]:
        dependents_by_target[dependency["target_id"]].append(dependency)

    queue = deque([(component_id, 0)])
    visited = {component_id}
    related = []
    blockers = []
    unknowns = []
    if target.get("product_key") == "moodle" and target_branch == "4.5" and not _version_at_least(target["version"], "4.1.2"):
        blockers.append({
            "component_id": component_id,
            "reason": ("Para llegar a Moodle 4.5 desde " + target["version"]
                       + " debes pasar primero por Moodle 4.1.2 o una versión posterior compatible"),
            "reference": "https://moodledev.io/general/releases/4.5",
            "provenance": "official",
        })
    if target.get("product_key") is not None:
        for dependency in inventory["dependencies"]:
            if dependency["source_id"] != component_id:
                continue
            required = component_by_id[dependency["target_id"]]
            if required.get("product_key") is None:
                continue
            prerequisite_rules = [rule for rule in rules if
                rule.get("source_product") == target.get("product_key") and
                rule.get("source_version_branch") == target_branch and
                rule.get("target_product") == required.get("product_key")]
            for rule in prerequisite_rules:
                if version_branch(required["version"]) not in rule["supported_target_branches"]:
                    blockers.append({
                        "component_id": required["id"],
                        "dependency_id": dependency["id"],
                        "reason": (target.get("name", component_id) + " " + target_branch
                                   + " requiere otra versión de " + required.get("name", required["id"])
                                   + "; la instalada es " + required["version"]),
                        "reference": rule["reference"],
                        "provenance": rule["provenance"],
                    })
    if target_branch is None:
        unknowns.append({
            "component_id": component_id,
            "reason": "No hay reglas de versión para este componente",
        })
    affected_system_ids = set(target["system_ids"])

    while queue:
        current_id, distance = queue.popleft()
        for dependency in dependents_by_target[current_id]:
            source = component_by_id[dependency["source_id"]]
            source_id = source["id"]
            if source_id in visited:
                continue
            visited.add(source_id)
            related.append({
                "component_id": source_id,
                "name": source.get("name", source_id),
                "distance": distance + 1,
            })
            affected_system_ids.update(source["system_ids"])
            queue.append((source_id, distance + 1))

            if current_id != component_id:
                plugin_rule = next((rule for rule in rules if
                    rule.get("source_name") == source.get("name") and
                    rule.get("source_internal_version") == source.get("internal_version") and
                    rule.get("target_product") == component_by_id[current_id].get("product_key")), None)
                reason = (source.get("name", source_id) + " " + source["version"]
                          + ": falta confirmar su compatibilidad después del cambio de "
                          + target.get("name", component_id))
                if plugin_rule:
                    branches = ", ".join(plugin_rule["supported_target_branches"])
                    reason = (source.get("name", source_id) + " " + source["version"]
                              + " (versión interna " + source["internal_version"] + ") admite Moodle "
                              + branches + "; si actualizas Moodle, revisa también este plugin")
                elif source.get("name") == "Edumy":
                    reason = ("Edumy " + source["version"]
                              + ": la documentación compartida no confirma su compatibilidad con una actualización de Moodle; consulta al fabricante")
                unknowns.append({
                    "component_id": source_id,
                    "reason": reason,
                    **({"reference": plugin_rule["reference"]} if plugin_rule else
                       {"reference": EDUMY_DOCS} if source.get("name") == "Edumy" else {}),
                })
                continue

            matching_rules = [rule for rule in rules if
                rule.get("target_product") == target.get("product_key") and
                ((source.get("product_key") is not None and
                  rule.get("source_product") == source.get("product_key") and
                  rule.get("source_version_branch") == version_branch(source["version"]) and
                  (not rule.get("source_min_version") or
                   _version_at_least(source["version"], rule["source_min_version"]))) or
                 (rule.get("source_name") == source.get("name") and
                  rule.get("source_internal_version") is not None and
                  rule.get("source_internal_version") == source.get("internal_version")))]
            if not matching_rules:
                reason = (source.get("name", source_id) + " " + source["version"]
                          + ": no se encontró una regla documentada para este cambio")
                if source.get("name") == "Edumy" and target.get("product_key") == "moodle":
                    reason = ("Edumy " + source["version"]
                              + ": la documentación compartida no confirma su compatibilidad con esta versión de Moodle; consulta al fabricante")
                unknowns.append({
                    "component_id": source_id,
                    "reason": reason,
                    **({"reference": EDUMY_DOCS} if source.get("name") == "Edumy" else {}),
                })
                continue
            for rule in matching_rules:
                if target_branch not in rule["supported_target_branches"]:
                    blockers.append({
                        "component_id": source_id,
                        "dependency_id": dependency["id"],
                        "reason": (
                            source.get("name", source_id)
                            + " " + source["version"]
                            + " no admite " + target.get("name", component_id) + " " + target_branch
                            + " según la regla documentada"
                        ),
                        "reference": rule["reference"],
                        "provenance": rule["provenance"],
                    })

    result = "blocked" if blockers else "unknown" if unknowns else "no_known_conflicts"
    actions = []
    if blockers:
        actions.append("Actualizar primero los componentes incompatibles y volver a simular")
    if unknowns:
        actions.append("Comprobar las versiones de los componentes pendientes en la documentación de sus autores")
    actions.append("Hacer una copia de seguridad y probar el cambio antes de aplicarlo")

    return {
        "component_id": component_id,
        "current_version": target["version"],
        "target_version": target_version,
        "target_version_available": "unknown",
        "result": result,
        "related_components": related,
        "affected_system_ids": sorted(affected_system_ids),
        "blockers": blockers,
        "unknowns": unknowns,
        "actions": actions,
        "inventory_modified": False,
    }
