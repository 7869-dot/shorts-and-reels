"""Single-owner Render entry point. Local development uses desk.py instead."""
import base64
import os
import re
import secrets
from pathlib import Path

from fastapi.responses import PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware

import desk


def configure(host, password, storage):
    if not re.fullmatch(r"[a-z0-9-]+\.onrender\.com", host):
        raise RuntimeError("Missing Render public hostname")
    if len(password) < 24 or not password.isascii() or password == desk.KEY:
        raise RuntimeError("Set a unique random ASCII STUDIO_PASSWORD (24+ characters)")
    if desk.KEY and not storage.is_mount():
        raise RuntimeError("Attach a persistent disk at /var/data before enabling the API")
    desk.HOSTS[:] = [host]
    origin = os.environ.get("FRONTEND_ORIGIN", "").rstrip("/")
    if not re.fullmatch(r"https://[a-z0-9-]+\.vercel\.app", origin):
        raise RuntimeError("Set FRONTEND_ORIGIN to your exact production https://...vercel.app URL")
    desk.ORIGIN = origin
    desk.OUT = storage / "newsroom" if desk.KEY else Path("/tmp/views-preview")
    desk.CAP = 10
    return base64.b64encode(("owner:" + password).encode("ascii")).decode("ascii")


def authenticated(header, expected):
    scheme, _, token = header.partition(" ")
    return (scheme.lower() == "basic" and token.isascii()
            and secrets.compare_digest(token, expected))


def build():
    expected = configure(os.getenv("RENDER_EXTERNAL_HOSTNAME", ""),
                         os.getenv("STUDIO_PASSWORD", ""), Path("/var/data"))
    app = desk.app

    @app.middleware("http")
    async def require_login(request, call_next):
        if request.url.path == "/healthz" and request.method in ("GET", "HEAD"):
            return PlainTextResponse("ok")
        if not authenticated(request.headers.get("authorization", ""), expected):
            return PlainTextResponse("Sign in to Views", status_code=401, headers={
                "WWW-Authenticate": 'Basic realm="Views"',
                "Cache-Control": "no-store"})
        return await call_next(request)
    return CORSMiddleware(app, allow_origins=[desk.ORIGIN],
                          allow_methods=["GET", "POST"],
                          allow_headers=["Authorization", "Content-Type"])
