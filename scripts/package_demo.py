"""Empaqueta solo el código y los datos ficticios de la demo."""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEMO_FILES = [
    "backend/__init__.py",
    "backend/handlers/__init__.py",
    "backend/handlers/demo.py",
    "backend/models/__init__.py",
    "backend/models/versions.py",
    "backend/services/__init__.py",
    "backend/services/demo.py",
    "backend/services/simulation.py",
    "backend/services/scenario.py",
    "backend/services/php_releases.py",
    "backend/services/moodle_releases.py",
    "backend/services/action_report.py",
    "backend/services/wordpress_plugin.py",
    "data/catalogs/compatibility.json",
    "data/research/demo_moodle45_ai.json",
    "data/samples/demo_infra.json",
]

def package(output):
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for name in DEMO_FILES:
            archive.write(ROOT / name, name)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python3 -m scripts.package_demo /ruta/wayahead-demo.zip")
    package(Path(sys.argv[1]))
