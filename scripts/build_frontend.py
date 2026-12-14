"""Prepara los archivos estáticos de la demo para Amplify."""
import argparse
from datetime import date
from hashlib import sha256
from backend.services.alerts import build_support_alerts
from backend.services.demo import get_demo_inventory
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
API_URL = re.compile(r"https://[a-z0-9]+\.execute-api\.[a-z0-9-]+\.amazonaws\.com")
ISSUER_URL = re.compile(r"https://cognito-idp\.[a-z0-9-]+\.amazonaws\.com/[a-z0-9-]+_[A-Za-z0-9]+")
COGNITO_URL = re.compile(r"https://[a-z0-9-]+\.auth\.[a-z0-9-]+\.amazoncognito\.com")
CLIENT_ID = re.compile(r"[a-z0-9]{20,40}")
FILES = ("index.html", "app.js", "inventory-view.js", "impact.js", "styles.css", "favicon.svg", "private.html", "private.bundle.js", "preview.bundle.js", "inventory-template.csv")

def demo_page():
    """Reutiliza la interfaz sin incluir Cognito ni los controles de escritura."""
    page = (FRONTEND / "private.html").read_text(encoding="utf-8")
    page = page.replace("/private-config.js", "/config.js").replace("/private.bundle.js", "/preview.bundle.js")
    page = page.replace("WayAhead · Espacio privado", "WayAhead · Demo completa")
    page = page.replace('aria-label="Espacio privado"', 'aria-label="Demo completa"')
    page = page.replace("Comprobando sesión…", "Abriendo la demo…")
    page = page.replace("Importar CSV", "Revisar CSV").replace("Cerrar sesión ↗", "Simulador rápido ↗")
    page = re.sub(r'<section id="login".*?</section>', "", page, flags=re.S)
    page = re.sub(r'<button id="(?:import-example|csv-import|delete-inventory|replace-example)".*?</button>',
                  "", page, flags=re.S)
    return page


def demo_example():
    inventory = get_demo_inventory()
    catalog = json.loads((ROOT / "data/catalogs/php_support.json").read_text())
    alerts = build_support_alerts(inventory, catalog, date.today())
    alerts["catalog"] = {"consulted_on": catalog["products"][0]["consulted_on"]}
    return {"inventory": inventory, "alerts": alerts}


def build(output, api_url, private_api, authority, client_id, cognito_domain):
    """Crea un ZIP con la demo y el acceso privado de prueba."""
    if (not API_URL.fullmatch(api_url) or not API_URL.fullmatch(private_api) or
            not ISSUER_URL.fullmatch(authority) or not CLIENT_ID.fullmatch(client_id) or
            not COGNITO_URL.fullmatch(cognito_domain)):
        raise ValueError("Configuración de frontend inválida")
    if not all((FRONTEND / name).is_file() for name in ("private.bundle.js", "preview.bundle.js")):
        raise FileNotFoundError("Ejecuta npm run build:private antes de empaquetar")
    csp = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        f"connect-src 'self' {api_url} {private_api} https://{urlsplit(authority).netloc} {cognito_domain}; "
        "img-src 'self'; object-src 'none'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    )
    headers = (
        "customHeaders:\n"
        "  - pattern: '**'\n"
        "    headers:\n"
        "      - key: Content-Security-Policy\n"
        f"        value: \"{csp}\"\n"
        "      - key: X-Content-Type-Options\n"
        "        value: nosniff\n"
        "      - key: Referrer-Policy\n"
        "        value: no-referrer\n"
        "      - key: X-Frame-Options\n"
        "        value: DENY\n"
    )
    output = Path(output)
    template_version = sha256((FRONTEND / "inventory-template.csv").read_bytes()).hexdigest()[:12]
    template_link = f'/inventory-template.csv?v={template_version}'
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("demo.html", demo_page().replace('/inventory-template.csv', template_link))
        archive.writestr("demo-example.json", json.dumps(demo_example(), ensure_ascii=False))
        for name in FILES:
            if name == "private.html":
                archive.writestr(name, (FRONTEND / name).read_text(encoding="utf-8").replace('/inventory-template.csv', template_link))
            else:
                archive.write(FRONTEND / name, name)
        archive.writestr("config.js", "window.WAY_AHEAD_DEMO_API_BASE = " + json.dumps(api_url) + ";\n")
        archive.writestr("private-config.js", "window.WAY_AHEAD_PRIVATE_CONFIG = " + json.dumps({
            "demoApi": api_url,
            "privateApi": private_api,
            "authority": authority,
            "clientId": client_id,
            "cognitoDomain": cognito_domain,
        }) + ";\n")
        archive.writestr("customHttp.yml", headers)
    return output

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--private-api", required=True)
    parser.add_argument("--authority", required=True)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--cognito-domain", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    build(args.output, args.api_url, args.private_api, args.authority, args.client_id, args.cognito_domain)
