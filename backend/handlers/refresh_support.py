"""Actualiza el catálogo compartido sin consultar inventarios privados."""

import json
import os
from datetime import datetime, timezone
from urllib.request import HTTPRedirectHandler, Request, build_opener

from backend.services.php_feed import FEED_URL, normalize_php_feed


MAX_FEED_BYTES = 256_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def fetch_php_feed():
    """Descarga solo la fuente pública de PHP con límite de tiempo y tamaño."""
    request = Request(FEED_URL, headers={"Accept": "application/json", "User-Agent": "WayAhead/0.1"})
    with build_opener(NoRedirect).open(request, timeout=8) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError("Respuesta inesperada de la fuente")
        body = response.read(MAX_FEED_BYTES + 1)
    if len(body) > MAX_FEED_BYTES:
        raise ValueError("Respuesta de fuente demasiado grande")
    return json.loads(body.decode("utf-8"))


def refresh(ddb, table_name, fetch=fetch_php_feed, as_of=None):
    """Guarda el catálogo únicamente después de validar toda la respuesta."""
    as_of = as_of or datetime.now(timezone.utc).date()
    catalog = normalize_php_feed(fetch(), as_of)
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    ddb.put_item(
        TableName=table_name,
        Item={
            "PK": {"S": "CATALOG#SUPPORT"}, "SK": {"S": "PHP"},
            "payload": {"S": payload}, "consulted_on": {"S": as_of.isoformat()},
        },
    )
    return {"consulted_on": as_of.isoformat(), "release_count": len(catalog["products"][0]["releases"])}


def handler(event, context):
    import boto3

    try:
        result = refresh(boto3.client("dynamodb"), os.environ["TABLE_NAME"])
        print("WayAhead: catálogo PHP actualizado")
        return result
    except Exception:
        print("WayAhead: falló la actualización del catálogo PHP")
        raise
