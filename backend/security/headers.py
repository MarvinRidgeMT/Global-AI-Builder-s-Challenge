"""S3: security headers on every API response (JSON and PDF only, so the CSP denies everything).

Pure ASGI middleware, added last in backend/app.py so it wraps every other layer: even the 413 that
BodyLimitMiddleware sends before the app runs gets these headers. A header the route set itself is kept.
The web pages get their own headers from frontend/proxy.ts and frontend/next.config.ts.
HSTS only in production (VERCEL_ENV=production or BILLBACK_ENV=production): never on localhost or previews.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Awaitable, Callable

from backend.errors import SERVER_ERROR_MESSAGE, error_body

log = logging.getLogger("billback")

Scope = dict[str, Any]
Message = dict[str, Any]
ASGIApp = Callable[[Scope, Callable[[], Awaitable[Message]], Callable[[Message], Awaitable[None]]], Awaitable[None]]

API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
HSTS = "max-age=63072000; includeSubDomains"
BASE_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (b"content-security-policy", API_CSP.encode()),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
    (b"permissions-policy", b"camera=(self), microphone=(), geolocation=()"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"x-frame-options", b"DENY"),
)
# FastAPI's interactive docs load scripts from a CDN; they are a developer tool, so they keep working.
_DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")


def is_production() -> bool:
    return os.getenv("VERCEL_ENV") == "production" or os.getenv("BILLBACK_ENV") == "production"


def merge(existing: list[tuple[bytes, bytes]], *, production: bool, csp: bool = True) -> list[tuple[bytes, bytes]]:
    """The response's own headers plus every security header it doesn't already have (new list)."""
    present = {name.lower() for name, _ in existing}
    wanted = [h for h in BASE_HEADERS if csp or h[0] != b"content-security-policy"]
    if production:
        wanted.append((b"strict-transport-security", HSTS.encode()))
    return list(existing) + [(name, value) for name, value in wanted if name not in present]


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Callable[[], Awaitable[Message]],
                       send: Callable[[Message], Awaitable[None]]) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        csp = not path.startswith(_DOCS_PATHS)
        production = is_production()
        started = False

        async def send_with_headers(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                message = {**message, "headers": merge(list(message.get("headers") or []),
                                                       production=production, csp=csp)}
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception as exc:
            # Starlette's own 500 page is sent by ServerErrorMiddleware, which sits *outside* this middleware,
            # so it would go out without these headers (and logs the exception text, which can hold bill
            # values). Answer here instead: the standard error body, the type and path only in the log.
            if started:
                raise
            log.error("unhandled %s on %s", type(exc).__name__, path)
            body = json.dumps(error_body("server_error", SERVER_ERROR_MESSAGE)).encode()
            await send_with_headers({"type": "http.response.start", "status": 500, "headers": [
                (b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
            await send({"type": "http.response.body", "body": body})
