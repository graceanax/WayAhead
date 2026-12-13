"""Despliega la infraestructura y el código de la API privada."""

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from scripts.package_api import package


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="wayahead")
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--origin", required=True)
    args = parser.parse_args()
    aws = shutil.which("aws") or str(Path.home() / ".local/bin/aws")
    common = ["--profile", args.profile, "--region", args.region]

    with TemporaryDirectory(prefix="wayahead-api-") as directory:
        archive = Path(directory) / "api.zip"
        package(archive)
        subprocess.run([
            aws, "cloudformation", "deploy",
            "--template-file", str(ROOT / "infrastructure/private-api.yaml"),
            "--stack-name", "wayahead-private-api",
            "--capabilities", "CAPABILITY_IAM",
            "--parameter-overrides", "FrontendOrigin=" + args.origin,
            "--no-fail-on-empty-changeset", *common,
        ], check=True)
        subprocess.run([
            aws, "lambda", "update-function-code",
            "--function-name", "wayahead-api",
            "--zip-file", "fileb://" + str(archive), *common,
        ], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([
            aws, "lambda", "wait", "function-updated",
            "--function-name", "wayahead-api", *common,
        ], check=True)
    print("API privada desplegada; probar autenticación antes de usarla")


if __name__ == "__main__":
    main()
