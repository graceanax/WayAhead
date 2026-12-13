"""Prepara pasos legibles para el ejemplo Moodle y PHP."""

import json
from pathlib import Path

from backend.models.versions import version_branch

MOODLE_41 = "https://moodledev.io/general/releases/4.1"
MOODLE_45 = "https://moodledev.io/general/releases/4.5"
BOTONES = "https://marketplace.moodle.com/plugins/format_buttons/versions"
EDUMY = "https://trovelearning.com/edumy"
BOOST = "https://docs.moodle.org/503/en/Boost_theme"
MOODLE_BACKUP = "https://docs.moodle.org/all/es/Respaldo_del_sitio"
PHP_EOL = "https://www.php.net/eol.php"
AI_RESEARCH_PATH = Path(__file__).resolve().parents[2] / "data/research/demo_moodle45_ai.json"

def backup_step(inventory, component_id, changes=()):
    """Incluye las guías de los sistemas afectados, también en cambios compartidos."""
    selected = {component_id, *(change["component_id"] for change in changes)}
    components = inventory["components"]
    targets = [item for item in components if item["id"] in selected]
    systems = {sid for item in targets for sid in item["system_ids"]}
    servers = {item["server_id"] for item in targets if item.get("component_type") == "os"}
    linked = [item for item in components if item.get("server_id") in servers
              or systems.intersection(item["system_ids"])]
    guides = []
    if any(item.get("component_type") == "os" and "ubuntu" in item["name"].lower() for item in targets):
        guides.append(("Ubuntu Server", "https://ubuntu.com/server/docs/how-to/backups/"))
    products = {item.get("product_key") for item in linked}
    if "moodle" in products:
        guides.append(("Moodle", MOODLE_BACKUP))
    if "wordpress" in products:
        guides.append(("WordPress", "https://developer.wordpress.org/advanced-administration/security/backup/"))
    if not guides or "moodle" in products:
        guides.append(("INCIBE · PDF", "https://www.incibe.es/sites/default/files/contenidos/guias/guia-copias-de-seguridad.pdf"))
    return {"title": "Hacer un respaldo completo y verificarlo",
            "detail": "Respaldar archivos, bases de datos y configuración de las aplicaciones afectadas. "
                      "Restaurar la copia en un entorno de prueba y comprobar que funciona antes de cambiar versiones.",
            "source_url": guides[0][1], "source_label": "Cómo hacer el respaldo",
            "guides": [{"label": name, "url": url} for name, url in guides]}


def build_combination_report(inventory, component_id, target_version, changes):
    """Explica cómo probar una combinación propuesta sin darla por aprobada."""
    target = next(item for item in inventory["components"] if item["id"] == component_id)
    is_moodle = target.get("product_key") == "moodle"
    steps = [backup_step(inventory, component_id, changes)]
    if is_moodle and version_branch(target["version"]) == "4.0" and version_branch(target_version) == "4.5":
        steps.append({"title": "Probar primero Moodle 4.1", "detail": (
            "Desde Moodle " + target["version"] +
            " probar un paso por Moodle 4.1.2 o posterior. Es una etapa temporal; después continuar a 4.5."),
            "source_url": MOODLE_45})
    selected = ", ".join(item["name"] + " " + item["target_version"] for item in changes)
    steps.append({"title": "Preparar la combinación elegida", "detail": (
        "En la copia, preparar " + selected + ". Comprobar el orden de los cambios con la documentación "
        "de cada producto; una versión puede requerir ajustes antes de instalar otra."),
        "source_url": BOTONES if any(item["name"] == "Botones" for item in changes) else None})
    steps.append({"title": "Probar el destino completo", "detail": (
        "Probar " + target["name"] + " " + target_version + " junto con las versiones propuestas. "
        "Revisar acceso, funciones principales, plugins y registros de errores; resolver los avisos antes de aplicar nada."),
        "source_url": MOODLE_45 if is_moodle and version_branch(target_version) == "4.5" else None})
    return {"title": "Ruta de prueba de la combinación", "status": "requires_testing",
            "summary": "Estos pasos corresponden a las versiones que elegiste para simular; no confirman que toda la combinación sea compatible.",
            "steps": steps, "ready_to_apply": False}

def _related_pair(inventory, component_id):
    by_id = {item["id"]: item for item in inventory["components"]}
    target = by_id.get(component_id) if component_id else None
    if target and target.get("product_key") == "moodle":
        moodle = target
        php = next((by_id[edge["target_id"]] for edge in inventory["dependencies"]
                    if edge["source_id"] == moodle["id"] and
                    by_id[edge["target_id"]].get("product_key") == "php"), None)
        return moodle, php
    if target and target.get("product_key") == "php":
        moodle = next((by_id[edge["source_id"]] for edge in inventory["dependencies"]
                       if edge["target_id"] == target["id"] and
                       by_id[edge["source_id"]].get("product_key") == "moodle"), None)
        return moodle, target
    moodle = next((item for item in inventory["components"] if item.get("product_key") == "moodle"), None)
    php = next((item for item in inventory["components"] if item.get("product_key") == "php"), None)
    return moodle, php

def build_action_report(inventory, php_catalog, moodle_catalog, component_id=None, include_ai=False):
    """Resume la secuencia de pruebas sin aplicar cambios."""
    moodle, php = _related_pair(inventory, component_id)
    if not php or not moodle or version_branch(moodle["version"]) != "4.0":
        return None
    php_83 = next((x for x in php_catalog["releases"] if x["branch"] == "8.3"), None)
    moodle_45 = next((x for x in moodle_catalog["releases"] if x["branch"] == "4.5"), None)
    if not php_83 or not moodle_45:
        return None
    names = {item["name"].casefold(): item for item in inventory["components"]
             if item["server_id"] == moodle["server_id"] and
             set(item["system_ids"]).intersection(moodle["system_ids"])}
    edumy = names.get("edumy")
    botones = names.get("botones")
    steps = [
        backup_step(inventory, moodle["id"]),
        {"title": "Subir primero a Moodle 4.1", "detail": (
            "Actualizar Moodle " + moodle["version"] + " a Moodle 4.1.22 en la copia. "
            "PHP " + php["version"] + " y Botones " + (botones["version"] if botones else "actual")
            + " pueden seguir en esta etapa. Probar acceso, cursos y tareas programadas. "
            "Moodle 4.1 es solo un paso temporal porque ya no recibe correcciones de seguridad."),
         "source_url": MOODLE_41},
    ]
    if edumy:
        steps.append({"title": "Revisar Edumy antes del siguiente salto", "detail": (
            "Pedir al proveedor la versión de Edumy compatible con Moodle " + moodle_45["version"]
            + " y comprobar la licencia. La instalación " + edumy["version"]
            + " no está confirmada. Si no hay versión adecuada, probar Boost en la copia "
            "y revisar diseño, bloques y cursos."),
            "source_url": EDUMY, "alternative_url": BOOST})
    steps.extend([
        {"title": "Preparar PHP para Moodle 4.5", "detail": (
            "En la copia con Moodle 4.1, cambiar PHP de " + php["version"]
            + " a 8.1 y comprobar que el campus sigue funcionando. PHP 8.1 es temporal; "
            "no dejarlo como versión final."),
         "source_url": MOODLE_45},
    ])
    if botones and botones.get("internal_version") == "2022020801":
        steps.append({"title": "Subir Moodle y Botones a 4.5", "detail": (
            "Actualizar Moodle a " + moodle_45["version"]
            + " y Botones a la edición 4.5 (interna 2025110405) en la misma prueba. "
            "Usar una versión confirmada de Edumy o Boost. Revisar cursos y formato de botones."),
            "source_url": BOTONES})
    else:
        steps.append({"title": "Subir Moodle a 4.5", "detail": (
            "Actualizar Moodle a " + moodle_45["version"]
            + " en la copia, con el tema y los plugins ya revisados. Probar los cursos."),
            "source_url": MOODLE_45})
    steps.append({"title": "Quedar en una configuración con soporte", "detail": (
        "Con Moodle " + moodle_45["version"] + " ya probado, cambiar PHP a " + php_83["version"]
        + " y repetir las pruebas de acceso, cursos, tareas programadas y copias. "
        "Solo después de validar toda la ruta, planificarla en producción."),
        "source_url": MOODLE_45})
    report = {
        "title": "Ruta propuesta para el LMS",
        "status": "requires_testing",
        "summary": ("Ruta en una copia: Moodle 4.0 → 4.1 → 4.5, con Botones y PHP "
                    "ajustados en cada etapa. Confirmar Edumy antes de llegar a 4.5."),
        "current_risk_source": PHP_EOL,
        "steps": steps,
        "ready_to_apply": False,
    }
    server = next((item for item in inventory["servers"] if item["id"] == moodle["server_id"]), None)
    if (include_ai and server and server["alias"] == "demo-lms" and moodle["version"] == "4.0.12" and
            php["version"] == "7.4.33" and edumy and edumy["version"] == "4.0.2" and
            botones and botones.get("internal_version") == "2022020801"):
        report["ai_research"] = json.loads(AI_RESEARCH_PATH.read_text(encoding="utf-8"))
    return report


def build_intermediate_report(inventory, component_id, target_version):
    """Explica qué probar al pasar de Moodle 4.0 a 4.1."""
    moodle, php = _related_pair(inventory, component_id)
    if (not moodle or not php or version_branch(moodle["version"]) != "4.0" or
            version_branch(target_version) != "4.1"):
        return None
    linked = {item["name"].casefold(): item for item in inventory["components"]
              if item["server_id"] == moodle["server_id"] and
              set(item["system_ids"]).intersection(moodle["system_ids"])}
    edumy = linked.get("edumy")
    botones = linked.get("botones")
    steps = [
        backup_step(inventory, moodle["id"]),
    ]
    if edumy:
        steps.append({"title": "Revisar el tema en la copia", "detail": (
            "Probar si Edumy " + edumy["version"] + " funciona con Moodle " + target_version
            + ". Si falla, usar Boost mientras se consulta al proveedor."),
            "source_url": EDUMY, "alternative_url": BOOST})
    detail = ("Subir Moodle " + moodle["version"] + " a " + target_version
              + " sin cambiar todavía PHP " + php["version"] + ".")
    if botones and botones.get("internal_version") == "2022020801":
        detail += " Botones actual aparece publicado para Moodle 4.1."
    detail += " Comprobar acceso, cursos y tareas programadas."
    steps.append({"title": "Probar Moodle " + target_version, "detail": detail,
                  "source_url": MOODLE_41})
    steps.append({"title": "Continuar hacia una versión con soporte", "detail": (
        "Moodle 4.1 ya no recibe correcciones de seguridad. Después de esta prueba, "
        "planificar el siguiente paso; la demo muestra la ruta a Moodle 4.5."),
        "source_url": MOODLE_45})
    return {"title": "Paso temporal a Moodle 4.1", "status": "requires_testing",
            "summary": "Este es el primer paso de la migración, no la versión final.",
            "steps": steps, "ready_to_apply": False}
