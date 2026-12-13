"""Prueba la API con usuarios ficticios que se eliminan al terminar."""

import argparse
import base64
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
AWS = str(Path.home() / ".local/bin/aws")


def aws_call(profile, region, operation, payload):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as file:
        os.chmod(file.name, 0o600)
        json.dump(payload, file)
        path = file.name
    try:
        result = subprocess.run(
            [AWS, *operation, "--cli-input-json", "file://" + path,
             "--profile", profile, "--region", region, "--output", "json"],
            text=True, capture_output=True, check=False,
        )
    finally:
        os.unlink(path)
    if result.returncode:
        raise RuntimeError("Falló la operación AWS " + " ".join(operation))
    return json.loads(result.stdout) if result.stdout.strip() else {}


def claim_sub(token):
    segment = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)))["sub"]


def request(base_url, route, token=None, body=None, method=None):
    headers = {"Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    method = method or ("POST" if data is not None else "GET")
    call = Request(base_url + route, data=data, headers=headers, method=method)
    try:
        with urlopen(call, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def expect(actual, expected, label):
    if actual != expected:
        raise RuntimeError(label + ": esperado " + str(expected) + ", recibido " + str(actual))
    print(label + ": " + str(actual))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="wayahead")
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--pool-id", required=True)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--table", default="wayahead-private")
    parser.add_argument("--inventory-json", default=str(ROOT / "data/samples/moodle_php.json"))
    args = parser.parse_args()
    fixture = json.loads(Path(args.inventory_json).read_text(encoding="utf-8"))
    created = []
    try:
        users = []
        for label in ("a", "b"):
            username = "wayahead-test-" + label + "-" + secrets.token_hex(5)
            password = secrets.token_urlsafe(24) + "A1!"
            aws_call(args.profile, args.region, ["cognito-idp", "admin-create-user"], {
                "UserPoolId": args.pool_id, "Username": username,
                "TemporaryPassword": password, "MessageAction": "SUPPRESS",
            })
            created.append({"username": username, "sub": None})
            aws_call(args.profile, args.region, ["cognito-idp", "admin-set-user-password"], {
                "UserPoolId": args.pool_id, "Username": username,
                "Password": password, "Permanent": True,
            })
            auth = aws_call(args.profile, args.region, ["cognito-idp", "admin-initiate-auth"], {
                "UserPoolId": args.pool_id, "ClientId": args.client_id,
                "AuthFlow": "ADMIN_USER_PASSWORD_AUTH",
                "AuthParameters": {"USERNAME": username, "PASSWORD": password},
            })["AuthenticationResult"]
            created[-1]["sub"] = claim_sub(auth["AccessToken"])
            users.append(auth)

        a, b = users
        expect(request(args.api_url, "/v1/inventory")[0], 401, "Sin token")
        expect(request(args.api_url, "/v1/inventory", a["IdToken"])[0], 401,
               "ID token rechazado")
        expect(request(args.api_url, "/v1/inventory", a["AccessToken"])[0], 200,
               "A consulta inventario vacío")
        expect(request(args.api_url, "/v1/alerts")[0], 401,
               "Avisos sin token rechazados")

        status, imported = request(args.api_url, "/v1/inventory/import", a["AccessToken"], {
            "expected_revision": 0, "inventory": fixture,
        })
        expect(status, 201, "A importa inventario ficticio")
        php_id = next(item["id"] for item in imported["inventory"]["components"]
                      if item["product_key"] == "php")
        php_version = next(item["version"] for item in imported["inventory"]["components"]
                           if item["product_key"] == "php")
        status, b_inventory = request(args.api_url, "/v1/inventory", b["AccessToken"])
        expect(status, 200, "B consulta su espacio")
        expect(len(b_inventory["inventory"]["components"]), 0, "B no ve componentes de A")
        status, a_alerts = request(args.api_url, "/v1/alerts", a["AccessToken"])
        expect(status, 200, "A consulta sus avisos")
        expect(a_alerts["catalog"]["origin"], "scheduled", "A ve el catálogo actualizado")
        expect(a_alerts["catalog"]["stale"], False, "Catálogo vigente")
        php_alert = next(item for item in a_alerts["alerts"]
                         if item["component_id"] == php_id)
        expect(php_alert["status"] in ("near_end", "ended"), True,
               "A recibe aviso de soporte PHP")
        status, b_alerts = request(args.api_url, "/v1/alerts", b["AccessToken"])
        expect(status, 200, "B consulta sus avisos")
        expect(b_alerts["alerts"], [], "B no ve avisos de A")
        expect(request(args.api_url, "/v1/simulations", b["AccessToken"], {
            "component_id": php_id, "target_version": "8.4.0",
        })[0], 404, "B no simula componente de A")
        status, simulation = request(args.api_url, "/v1/simulations", a["AccessToken"], {
            "component_id": php_id, "target_version": "8.4.0",
        })
        expect(status, 200, "A simula")
        expect(simulation["result"], "blocked", "Bloqueo Moodle/PHP")
        status, after = request(args.api_url, "/v1/inventory", a["AccessToken"])
        expect(status, 200, "A recupera inventario")
        expect(next(item["version"] for item in after["inventory"]["components"]
                    if item["id"] == php_id), php_version, "Simulación no cambia PHP")
        expect(request(args.api_url, "/v1/inventory/import", a["AccessToken"], {
            "expected_revision": 0, "inventory": fixture,
        })[0], 409, "Segunda importación rechazada")
        expect(request(args.api_url, "/v1/inventory", b["AccessToken"],
                       {"expected_revision": 1}, "DELETE")[0], 404,
               "B no elimina inventario de A")
        expect(request(args.api_url, "/v1/inventory", a["AccessToken"],
                       {"expected_revision": 2}, "DELETE")[0], 409,
               "Eliminación con revisión vieja rechazada")
        expect(request(args.api_url, "/v1/inventory", a["AccessToken"],
                       {"expected_revision": 1}, "DELETE")[0], 200,
               "A elimina su inventario")
        status, cleared = request(args.api_url, "/v1/inventory", a["AccessToken"])
        expect(status, 200, "A consulta después de eliminar")
        expect(cleared["inventory"]["components"], [], "Inventario eliminado")
    finally:
        for user in created:
            if user["sub"]:
                for sk in ("META", "INVENTORY"):
                    aws_call(args.profile, args.region, ["dynamodb", "delete-item"], {
                        "TableName": args.table,
                        "Key": {"PK": {"S": "USER#" + user["sub"]}, "SK": {"S": sk}},
                    })
            aws_call(args.profile, args.region, ["cognito-idp", "admin-delete-user"], {
                "UserPoolId": args.pool_id, "Username": user["username"],
            })
        print("Usuarios y datos ficticios retirados")


if __name__ == "__main__":
    main()
