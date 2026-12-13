"""Publica la actualización programada del catálogo de soporte."""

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
    parser.add_argument("--schedule-state", choices=("DISABLED", "ENABLED"), default="DISABLED")
    args = parser.parse_args()
    aws = shutil.which("aws") or str(Path.home() / ".local/bin/aws")
    common = ["--profile", args.profile, "--region", args.region]
    with TemporaryDirectory(prefix="wayahead-support-") as directory:
        archive = Path(directory) / "support.zip"
        package(archive)
        subprocess.run([
            aws, "cloudformation", "deploy",
            "--template-file", str(ROOT / "infrastructure/support-refresh.yaml"),
            "--stack-name", "wayahead-support-refresh",
            "--capabilities", "CAPABILITY_IAM",
            "--parameter-overrides", "ScheduleState=" + args.schedule_state,
            "--no-fail-on-empty-changeset", *common,
        ], check=True)
        subprocess.run([
            aws, "lambda", "update-function-code",
            "--function-name", "wayahead-refresh-support",
            "--zip-file", "fileb://" + str(archive), *common,
        ], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([
            aws, "lambda", "wait", "function-updated",
            "--function-name", "wayahead-refresh-support", *common,
        ], check=True)
    print("Actualizador publicado; programación " + args.schedule_state.lower())


if __name__ == "__main__":
    main()
