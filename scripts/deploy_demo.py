"""Despliega la demo pública con su código y datos ficticios."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from scripts.package_demo import package

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="wayahead")
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--origin", required=True)
    args = parser.parse_args()
    aws = shutil.which("aws") or str(Path.home() / ".local/bin/aws")
    common = ["--profile", args.profile, "--region", args.region]
    with TemporaryDirectory(prefix="wayahead-demo-") as directory:
        archive = Path(directory) / "demo.zip"
        package(archive)
        subprocess.run([
            aws, "cloudformation", "deploy",
            "--template-file", str(ROOT / "infrastructure/public-demo.yaml"),
            "--stack-name", "wayahead-public-demo",
            "--capabilities", "CAPABILITY_IAM",
            "--parameter-overrides", "DemoOrigin=" + args.origin,
            "--no-fail-on-empty-changeset", *common,
        ], check=True)
        subprocess.run([
            aws, "lambda", "update-function-code",
            "--function-name", "wayahead-demo",
            "--zip-file", "fileb://" + str(archive), *common,
        ], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([
            aws, "lambda", "wait", "function-updated",
            "--function-name", "wayahead-demo", *common,
        ], check=True)
    print("Demo pública desplegada; comprobar rutas y aislamiento")

if __name__ == "__main__":
    main()
