"""Publica la página estática de la demo en Amplify."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.request import Request, urlopen

from scripts.build_frontend import build

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-id", required=True)
    parser.add_argument("--branch", default="demo")
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--private-api", required=True)
    parser.add_argument("--authority", required=True)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--cognito-domain", required=True)
    parser.add_argument("--profile", default="wayahead")
    parser.add_argument("--region", default="us-east-2")
    args = parser.parse_args()
    aws = shutil.which("aws") or str(Path.home() / ".local/bin/aws")
    common = ["--profile", args.profile, "--region", args.region, "--output", "json"]

    def call(*parts):
        result = subprocess.run([aws, "amplify", *parts, *common], capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError("Amplify rechazó la operación: " + parts[0])
        return json.loads(result.stdout)

    with TemporaryDirectory(prefix="wayahead-front-") as directory:
        subprocess.run(["npm", "run", "build:private"], check=True, stdout=subprocess.DEVNULL)
        archive = build(Path(directory) / "site.zip", args.api_url, args.private_api,
                        args.authority, args.client_id, args.cognito_domain)
        deployment = call("create-deployment", "--app-id", args.app_id, "--branch-name", args.branch)
        upload_url = deployment["zipUploadUrl"]
        try:
            request = Request(upload_url, data=archive.read_bytes(), method="PUT")
            with urlopen(request, timeout=30) as response:
                if response.status not in (200, 201, 204):
                    raise RuntimeError("Carga incompleta")
        except Exception:
            raise RuntimeError("No se pudo subir el paquete de la página") from None
        job_id = deployment["jobId"]
        call("start-deployment", "--app-id", args.app_id, "--branch-name", args.branch, "--job-id", job_id)
        for _ in range(30):
            status = call("get-job", "--app-id", args.app_id, "--branch-name", args.branch, "--job-id", job_id)["job"]["summary"]["status"]
            if status == "SUCCEED":
                print("Página publicada correctamente")
                return
            if status in ("FAILED", "CANCELLED"):
                raise RuntimeError("La publicación terminó con estado " + status)
            time.sleep(2)
        raise TimeoutError("La publicación sigue en proceso; revisar el trabajo " + job_id)

if __name__ == "__main__":
    main()
