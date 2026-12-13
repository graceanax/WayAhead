"""Comprueba Bedrock con una cuenta ficticia y elimina sus datos al terminar."""

import argparse
import json
from pathlib import Path
import secrets

from scripts.check_private_api import aws_call, claim_sub, expect, request

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="wayahead")
    parser.add_argument("--region", default="us-east-2")
    parser.add_argument("--pool-id", required=True)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--api-url", required=True)
    args = parser.parse_args()
    username = "wayahead-research-" + secrets.token_hex(5)
    password = secrets.token_urlsafe(24) + "A1!"
    owner = None
    created = False
    try:
        aws_call(args.profile, args.region, ["cognito-idp", "admin-create-user"], {
            "UserPoolId": args.pool_id, "Username": username,
            "TemporaryPassword": password, "MessageAction": "SUPPRESS",
        })
        created = True
        aws_call(args.profile, args.region, ["cognito-idp", "admin-set-user-password"], {
            "UserPoolId": args.pool_id, "Username": username,
            "Password": password, "Permanent": True,
        })
        auth = aws_call(args.profile, args.region, ["cognito-idp", "admin-initiate-auth"], {
            "UserPoolId": args.pool_id, "ClientId": args.client_id,
            "AuthFlow": "ADMIN_USER_PASSWORD_AUTH",
            "AuthParameters": {"USERNAME": username, "PASSWORD": password},
        })["AuthenticationResult"]
        token = auth["AccessToken"]
        owner = claim_sub(token)
        inventory = json.loads((ROOT / "data/samples/demo_lms.json").read_text(encoding="utf-8"))
        theme = next(x for x in inventory["components"] if x["component_type"] == "theme")
        theme["name"] = "Tema ficticio"
        theme["version"] = "2.1"
        import_status, imported = request(args.api_url, "/v1/inventory/import", token, {
            "expected_revision": 0, "inventory": inventory,
        })
        expect(import_status, 201, "Inventario ficticio importado")
        imported_theme = next(x for x in imported["inventory"]["components"]
                              if x["name"] == "Tema ficticio")
        expect(request(args.api_url, "/v1/research", body={})[0], 401,
               "Investigación sin token rechazada")
        status, result = request(args.api_url, "/v1/research", token, {
            "component_id": imported_theme["id"], "target_version": "4.5.17",
            "source_url": "https://example.org/docs",
            "source_text": "Tema ficticio 2.1 supports Moodle 4.5 and includes updated course pages.",
        })
        expect(status, 200, "Investigación con Bedrock")
        expect(result["verification"], "user_supplied_unverified", "Fuente marcada sin verificar")
        expect(result["claim"] in {"compatible", "insufficient"}, True, "Resultado limitado a la cita")
        print("Resultado: " + result["claim"])
        demo = json.loads((ROOT / "data/samples/demo_infra.json").read_text(encoding="utf-8"))
        status, replaced = request(args.api_url, "/v1/inventory/replace", token, {
            "expected_revision": 1, "inventory": demo,
        })
        expect(status, 200, "Ejemplo de dos servidores reemplazado")
        expect(len(replaced["inventory"]["servers"]), 2, "Dos servidores aislados")
        smtp = next(item for item in replaced["inventory"]["components"]
                    if item["name"] == "WP Mail SMTP")
        release_status, release = request(args.api_url, "/v1/wp-mail-smtp-version", token)
        expect(release_status, 200, "Versión oficial de SMTP consultada")
        status, simulation = request(args.api_url, "/v1/simulations", token, {
            "component_id": smtp["id"], "target_version": release["version"],
        })
        expect(status, 200, "Simulación privada de SMTP")
        expect(simulation["result"], "no_known_conflicts", "Sin bloqueos conocidos")
        expect(simulation["scope"]["server_alias"], "demo-tienda", "Resultado en servidor correcto")
        moodle_component = next(item for item in replaced["inventory"]["components"]
                                if item["product_key"] == "moodle")
        status, moodle_simulation = request(args.api_url, "/v1/simulations", token, {
            "component_id": moodle_component["id"], "target_version": "4.5.17",
        })
        expect(status, 200, "Simulación privada de Moodle")
        expect(moodle_simulation["action_report"]["ai_research"]["scenario"],
               "demo-lms:moodle-4.5", "Análisis de IA visible en impacto privado")
    finally:
        if owner:
            for sk in ("META", "INVENTORY"):
                aws_call(args.profile, args.region, ["dynamodb", "delete-item"], {
                    "TableName": "wayahead-private",
                    "Key": {"PK": {"S": "USER#" + owner}, "SK": {"S": sk}},
                })
            # La consulta de cuota es diaria y no contiene documentación ni inventario.
            from datetime import datetime, timezone
            today = datetime.now(timezone.utc).date().isoformat()
            aws_call(args.profile, args.region, ["dynamodb", "delete-item"], {
                "TableName": "wayahead-private",
                "Key": {"PK": {"S": "USER#" + owner}, "SK": {"S": "RESEARCH#" + today}},
            })
        if created:
            aws_call(args.profile, args.region, ["cognito-idp", "admin-delete-user"], {
                "UserPoolId": args.pool_id, "Username": username,
            })
            print("Cuenta y datos ficticios retirados")

if __name__ == "__main__":
    main()
