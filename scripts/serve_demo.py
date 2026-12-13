"""Muestra una demo local que solo usa datos ficticios."""
import json
from datetime import date
from backend.services.alerts import build_support_alerts
from backend.services.demo import get_demo_inventory
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from backend.handlers.demo import handle_request, MAX_BODY_BYTES

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/private.html": ("private.html", "text/html; charset=utf-8"),
    "/private-config.js": ("private-config.js", "text/javascript; charset=utf-8"),
    "/private.bundle.js": ("private.bundle.js", "text/javascript; charset=utf-8"),
    "/dashboard.js": ("dashboard.js", "text/javascript; charset=utf-8"),
    "/preview.js": ("preview.js", "text/javascript; charset=utf-8"),
    "/inventory-template.csv": ("inventory-template.csv", "text/csv; charset=utf-8"),
    "/impact.js": ("impact.js", "text/javascript; charset=utf-8"),
    "/inventory-view.js": ("inventory-view.js", "text/javascript; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/config.js": ("config.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
}
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}

class DemoHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, value):
        self._send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        if self.path == "/preview":
            page = (FRONTEND / "private.html").read_text(encoding="utf-8")
            page = page.replace('src="/private.bundle.js" defer', 'src="/preview.js" type="module"')
            self._send(200, page.encode(), "text/html; charset=utf-8")
        elif self.path == "/preview/alerts":
            catalog = json.loads((ROOT / "data/catalogs/php_support.json").read_text())
            result = build_support_alerts(get_demo_inventory(), catalog, date.today())
            result["catalog"] = {"consulted_on": catalog["products"][0]["consulted_on"]}
            self._json(200, result)
        elif self.path.startswith("/demo/"):
            response = handle_request({"routeKey": "GET " + self.path})
            self._send(response["statusCode"], response["body"].encode())
        elif self.path in FILES:
            name, content_type = FILES[self.path]
            self._send(200, (FRONTEND / name).read_bytes(), content_type)
        else:
            self._json(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if self.path != "/demo/simulate":
            self._json(404, {"error": "Ruta no encontrada"})
            return
        try:
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Se requiere JSON")
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1 or size > MAX_BODY_BYTES:
                raise ValueError("Solicitud inválida o demasiado grande")
            body = self.rfile.read(size).decode("utf-8")
        except ValueError:
            self._json(400, {"error": "Solicitud inválida"})
            return
        response = handle_request({"routeKey": "POST /demo/simulate", "body": body})
        self._send(response["statusCode"], response["body"].encode())

    def log_message(self, format, *args):
        print("Demo local:", format % args)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8765), DemoHandler)
    print("Demo ficticia disponible en http://127.0.0.1:8765")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
