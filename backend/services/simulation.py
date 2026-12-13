"""Simula cambios de versión en las dependencias del inventario."""

from collections import defaultdict, deque

from backend.models.versions import version_branch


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
        version_branch(component.get("version"))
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
    target_branch = version_branch(target_version)
    target = component_by_id[component_id]

    dependents_by_target = defaultdict(list)
    for dependency in inventory["dependencies"]:
        dependents_by_target[dependency["target_id"]].append(dependency)

    queue = deque([(component_id, 0)])
    visited = {component_id}
    related = []
    blockers = []
    unknowns = []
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
                unknowns.append({
                    "component_id": source_id,
                    "reason": "Relación indirecta: revisar el efecto del cambio",
                })
                continue

            matching_rules = [
                rule for rule in rules
                if rule.get("source_product") == source.get("product_key")
                and rule.get("source_version_branch") == version_branch(source["version"])
                and rule.get("target_product") == target.get("product_key")
            ]
            if not matching_rules:
                unknowns.append({
                    "component_id": source_id,
                    "reason": "No hay una regla documentada para esta dependencia",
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
        actions.append("Revisar la compatibilidad oficial antes de cambiar la versión")
    if unknowns:
        actions.append("Verificar las dependencias sin regla documentada")
    actions.append("Preparar respaldo y probar el cambio en un entorno controlado")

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
