"""Valida la importación inicial de un inventario en JSON."""

import json
import re
from uuid import uuid4

from backend.models.versions import version_branch


BAD_TEXT = re.compile(r"[<>\x00-\x1f\x7f]")
FORMULA_START = re.compile(r"^[\s]*[=+@-]")
PRODUCTS = {"moodle", "php", "wordpress", "mariadb"}
COMPONENT_TYPES = {"os", "platform", "database", "runtime", "theme", "plugin", "other"}
LIMITS = {"servers": 100, "systems": 200, "components": 500, "dependencies": 1000}


def _text(value, field):
    if not isinstance(value, str) or not value or len(value) > 100:
        raise ValueError(field + " inválido")
    if BAD_TEXT.search(value) or FORMULA_START.search(value):
        raise ValueError(field + " contiene caracteres no permitidos")
    return value


def _records(data, name):
    records = data.get(name)
    if not isinstance(records, list) or len(records) > LIMITS[name]:
        raise ValueError(name + " inválidos o excesivos")
    return records


def _id_map(records, allowed_keys, name):
    result = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != allowed_keys:
            raise ValueError(name + " con campos inválidos")
        local_id = _text(record["id"], "ID")
        if len(local_id) > 64 or local_id in result:
            raise ValueError(name + " con ID duplicado o excesivo")
        result[local_id] = uuid4().hex
    return result


def normalize_initial_inventory(data):
    """Asigna nuevos IDs y comprueba que las referencias existan."""
    if not isinstance(data, dict) or set(data) != {
        "schema_version", "servers", "systems", "components", "dependencies"
    } or type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("Esquema de inventario inválido")
    servers = _records(data, "servers")
    systems = _records(data, "systems")
    components = _records(data, "components")
    dependencies = _records(data, "dependencies")
    server_ids = _id_map(servers, {"id", "alias"}, "Servidor")
    system_ids = _id_map(systems, {"id", "alias", "server_id"}, "Sistema")
    component_keys = {"id", "name", "product_key", "version", "server_id", "system_ids"}
    component_ids = {}
    for item in components:
        if (not isinstance(item, dict) or not component_keys <= set(item) or
                not set(item) <= component_keys | {"component_type", "internal_version"}):
            raise ValueError("Componente con campos inválidos")
        local_id = _text(item["id"], "ID")
        if len(local_id) > 64 or local_id in component_ids:
            raise ValueError("Componente con ID duplicado o excesivo")
        component_ids[local_id] = uuid4().hex
    dependency_ids = _id_map(
        dependencies, {"id", "source_id", "target_id"}, "Dependencia"
    )
    if not servers or not systems or not components:
        raise ValueError("El inventario inicial requiere servidor, sistema y componente")

    normalized_servers = [
        {"id": server_ids[item["id"]], "alias": _text(item["alias"], "Alias")}
        for item in servers
    ]
    normalized_systems = []
    system_server = {}
    for item in systems:
        if not isinstance(item["server_id"], str) or item["server_id"] not in server_ids:
            raise ValueError("Servidor de sistema inexistente")
        system_server[item["id"]] = item["server_id"]
        normalized_systems.append({
            "id": system_ids[item["id"]],
            "alias": _text(item["alias"], "Alias"),
            "server_id": server_ids[item["server_id"]],
        })

    normalized_components = []
    for item in components:
        if not isinstance(item["server_id"], str) or item["server_id"] not in server_ids:
            raise ValueError("Servidor de componente inexistente")
        if (not isinstance(item["system_ids"], list) or
                len(item["system_ids"]) > 30 or
                not all(isinstance(x, str) for x in item["system_ids"])):
            raise ValueError("Sistemas de componente inválidos")
        if len(set(item["system_ids"])) != len(item["system_ids"]):
            raise ValueError("Sistema de componente duplicado")
        if any(system_id not in system_ids or
               system_server[system_id] != item["server_id"]
               for system_id in item["system_ids"]):
            raise ValueError("Sistema de componente inexistente o en otro servidor")
        product_key = item["product_key"]
        if product_key is not None and (
            not isinstance(product_key, str) or product_key not in PRODUCTS
        ):
            raise ValueError("Producto no cubierto en esta primera importación")
        if not isinstance(item["version"], str) or len(item["version"]) > 64:
            raise ValueError("Versión inválida")
        _text(item["version"], "Versión")
        if product_key is not None:
            version_branch(item["version"])
        component_type = item.get("component_type")
        if component_type is not None and (
            not isinstance(component_type, str) or component_type not in COMPONENT_TYPES
        ):
            raise ValueError("Tipo de componente inválido")
        internal_version = item.get("internal_version")
        if internal_version is not None:
            if not isinstance(internal_version, str) or len(internal_version) > 64:
                raise ValueError("Versión interna inválida")
            _text(internal_version, "Versión interna")
        normalized = {
            "id": component_ids[item["id"]],
            "name": _text(item["name"], "Nombre"),
            "product_key": product_key,
            "version": item["version"],
            "server_id": server_ids[item["server_id"]],
            "system_ids": [system_ids[x] for x in item["system_ids"]],
        }
        if component_type is not None:
            normalized["component_type"] = component_type
        if internal_version is not None:
            normalized["internal_version"] = internal_version
        normalized_components.append(normalized)

    normalized_dependencies = []
    for item in dependencies:
        if (not isinstance(item["source_id"], str) or
                not isinstance(item["target_id"], str) or
                item["source_id"] not in component_ids or
                item["target_id"] not in component_ids or
                item["source_id"] == item["target_id"]):
            raise ValueError("Referencia de dependencia inválida")
        normalized_dependencies.append({
            "id": dependency_ids[item["id"]],
            "source_id": component_ids[item["source_id"]],
            "target_id": component_ids[item["target_id"]],
        })

    result = {
        "schema_version": 1,
        "servers": normalized_servers,
        "systems": normalized_systems,
        "components": normalized_components,
        "dependencies": normalized_dependencies,
    }
    if len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > 300_000:
        raise ValueError("Inventario excede el límite de almacenamiento")
    return result
