"""Funciones para manejar versiones numéricas como 8.2 o 8.2.36."""

import re


VERSION_PATTERN = re.compile(r"^[0-9]+\.[0-9]+(?:\.[0-9]+)?$")


def version_branch(version):
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        raise ValueError("La versión debe tener formato mayor.menor[.parche]")
    return ".".join(version.split(".")[:2])
