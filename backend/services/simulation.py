"""Simula cambios de versión en las dependencias del inventario."""

from collections import defaultdict, deque
import re

from backend.models.versions import version_branch
from backend.services.action_report import backup_step


BAD_VERSION_TEXT = re.compile(r"[<>\x00-\x1f\x7f]|^\s*[=+@-]")
EDUMY_DOCS = "https://trovelearning.com/edumy"
MOODLE_NEW_REQUIREMENTS = {
    "5.1": {"from": "4.2.3", "php": "8.2.0", "mariadb": "10.11.0"},
    "5.2": {"from": "4.4.0", "php": "8.3.0", "mariadb": "10.11.0"},
    "5.3": {"from": "4.4.0", "php": "8.3.0", "mariadb": "11.4.0"},
}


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
    compatibility = []
    if target.get("product_key") == "moodle" and target_branch in {"4.1", "4.2", "4.3", "4.4", "5.0"}:
        unknowns.append({
            "component_id": component_id,
            "reason": ("Moodle " + target_branch + " ya no recibe correcciones de seguridad. "
                       "Úsala solo como paso temporal en una copia y continúa hacia una versión con soporte."),
            "reference": "https://moodledev.io/general/releases",
            "kind": "security_notice",
        })
    if target.get("product_key") == "moodle" and target_branch == "4.5":
        reference = "https://moodledev.io/general/releases/4.5"
        ready = _version_at_least(target["version"], "4.1.2")
        action = ("Prueba la migración y comprueba el acceso a los cursos." if ready else
                  "Pasa primero por Moodle 4.1.2 o posterior en una copia. No dejes la rama 4.1 en producción.")
        compatibility.append({"component_id": component_id, "name": "Moodle de origen", "version": target["version"],
                              "status": "pass" if ready else "blocked", "requirements": ["Moodle ≥ 4.1.2 para llegar a 4.5"],
                              "action": action, "reference": reference})
        if not ready:
            blockers.append({"component_id": component_id, "reason": action, "reference": reference,
                             "provenance": "official"})
        for dep in inventory["dependencies"]:
            if dep["source_id"] != component_id:
                continue
            db = component_by_id[dep["target_id"]]
            if db.get("product_key") != "mariadb":
                continue
            ok = _version_at_least(db["version"], "10.6.7")
            action = ("Mantén esta versión para la prueba y verifica que se restauren los cursos." if ok else
                      "Sube MariaDB a 10.6.7 o posterior antes de migrar Moodle.")
            compatibility.append({"component_id": db["id"], "name": "MariaDB", "version": db["version"],
                                  "status": "pass" if ok else "blocked", "requirements": ["MariaDB ≥ 10.6.7"],
                                  "action": action, "reference": reference})
            if not ok:
                blockers.append({"component_id": db["id"], "dependency_id": dep["id"], "reason": action,
                                 "reference": reference, "provenance": "official"})
    if target.get("product_key") == "moodle" and target_branch in MOODLE_NEW_REQUIREMENTS:
        requirements = MOODLE_NEW_REQUIREMENTS[target_branch]
        reference = "https://moodledev.io/general/releases/" + target_branch
        found_requirements = set()
        if not _version_at_least(target["version"], requirements["from"]):
            blockers.append({"component_id": component_id,
                             "reason": ("Moodle " + target_branch + " exige partir de Moodle "
                                        + requirements["from"] + " o posterior. El inventario tiene "
                                        + target["version"] + "; necesitas etapas intermedias."),
                             "reference": reference, "provenance": "official"})
        for dependency in inventory["dependencies"]:
            if dependency["source_id"] != component_id:
                continue
            required = component_by_id[dependency["target_id"]]
            key = required.get("product_key")
            if key not in {"php", "mariadb"}:
                continue
            found_requirements.add(key)
            minimum = requirements[key]
            if not _version_at_least(required["version"], minimum):
                blockers.append({"component_id": required["id"], "dependency_id": dependency["id"],
                                 "reason": ("Moodle " + target_branch + " requiere " + required["name"]
                                            + " " + minimum + " o posterior; el inventario tiene "
                                            + required["version"] + "."),
                                 "reference": reference, "provenance": "official"})
        for key in {"php", "mariadb"} - found_requirements:
            unknowns.append({"component_id": component_id,
                             "reason": ("No hay un componente " + ("PHP" if key == "php" else "MariaDB")
                                        + " relacionado en el inventario. Comprueba el requisito de Moodle "
                                        + target_branch + "."), "reference": reference})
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
                allowed = rule["supported_target_branches"]
                ok = version_branch(required["version"]) in allowed
                reason = ("Prueba las funciones principales de " + target["name"] + " con esta versión." if ok else
                          "Para " + target["name"] + " " + target_branch + " prueba " + required["name"] +
                          " de una de estas ramas: " + ", ".join(allowed) + ".")
                compatibility.append({"component_id": required["id"], "name": required["name"],
                                      "version": required["version"], "status": "pass" if ok else "blocked",
                                      "requirements": [target["name"] + " " + target_branch + " admite " +
                                                       required["name"] + " " + ", ".join(allowed)],
                                      "action": reason, "reference": rule["reference"]})
                if not ok:
                    blockers.append({
                        "component_id": required["id"],
                        "dependency_id": dependency["id"],
                        "reason": reason,
                        "reference": rule["reference"],
                        "provenance": rule["provenance"],
                    })
    if target_branch is None:
        unknowns.append({
            "component_id": component_id,
            "reason": target["name"] + " no tiene requisitos registrados para " + target_version + ". Prueba el cambio en una copia y compara los registros de errores antes y después.",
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
                    reason = ("No sabemos si Edumy " + source["version"]
                              + " funciona con el Moodle elegido. El proveedor ofrece versiones nuevas: consulta cuál necesitas o prueba Boost en una copia.")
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
                    reason = ("No sabemos si Edumy " + source["version"]
                              + " funciona con Moodle " + target_version
                              + ". En una copia, abre un curso, activa la edición y prueba una entrega. Si falla, repite con Boost para aislar el problema del tema.")
                unknowns.append({
                    "component_id": source_id,
                    "reason": reason,
                    **({"reference": EDUMY_DOCS} if source.get("name") == "Edumy" else {}),
                })
                continue
            for rule in matching_rules:
                allowed = rule["supported_target_branches"]
                ok = target_branch in allowed
                name = source.get("name", source_id)
                reason = ("Prueba " + name + " con " + target["name"] + " " + target_version + "." if ok else
                          name + " " + source["version"] + " admite " + target["name"] + " " +
                          ", ".join(allowed) + ". La rama " + target_branch + " queda fuera de ese rango.")
                if name == "Botones" and target_branch == "4.5" and not ok:
                    reason += " Selecciona Botones 4.5 (edición 2025110405) y vuelve a probar."
                compatibility.append({"component_id": source_id, "name": name, "version": source["version"],
                                      "status": "pass" if ok else "blocked",
                                      "requirements": ["Admite " + target["name"] + " " + ", ".join(allowed)],
                                      "action": reason, "reference": rule["reference"]})
                if not ok:
                    blockers.append({
                        "component_id": source_id,
                        "dependency_id": dependency["id"],
                        "reason": reason,
                        "reference": rule["reference"],
                        "provenance": rule["provenance"],
                    })

    result = "blocked" if blockers else "unknown" if unknowns else "no_known_conflicts"
    actions = [backup_step(inventory, component_id)]
    if blockers:
        actions.append("Actualizar primero los componentes incompatibles y volver a simular")
    if unknowns:
        actions.append("Comprobar las versiones de los componentes pendientes en la documentación de sus autores")
    actions.append("Probar los cambios en la copia antes de aplicarlos al sistema en uso")

    return {
        "component_id": component_id,
        "current_version": target["version"],
        "target_version": target_version,
        "target_version_available": "unknown",
        "result": result,
        "related_components": related,
        "affected_system_ids": sorted(affected_system_ids),
        "compatibility": compatibility,
        "blockers": blockers,
        "unknowns": unknowns,
        "actions": actions,
        "inventory_modified": False,
    }

def add_scope(result, inventory, component_id):
    """Agrega el servidor y las aplicaciones relacionadas al resultado."""
    component = next(item for item in inventory["components"] if item["id"] == component_id)
    server = next(item for item in inventory["servers"] if item["id"] == component["server_id"])
    systems = {item["id"]: item["alias"] for item in inventory["systems"]}
    result["scope"] = {
        "server_alias": server["alias"],
        "system_aliases": [systems[system_id] for system_id in component["system_ids"]],
        "affected_system_aliases": [systems[system_id] for system_id in result["affected_system_ids"]],
    }
    return result
