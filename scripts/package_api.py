"""Prepara el archivo ZIP con lo necesario para ejecutar la API en Lambda."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = [
    *sorted((ROOT / "backend").rglob("*.py")),
    ROOT / "data/catalogs/compatibility.json",
    ROOT / "data/catalogs/php_support.json",
    ROOT / "data/research/demo_moodle45_ai.json",
]


def package(output):
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in RUNTIME_FILES:
            archive.write(path, path.relative_to(ROOT))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python3 -m scripts.package_api /ruta/wayahead-api.zip")
    package(Path(sys.argv[1]))
