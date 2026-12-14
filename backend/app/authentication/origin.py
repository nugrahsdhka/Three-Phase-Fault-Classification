"""Tolak request pengubah data yang datang dari origin lain.

Lapisan ini melindungi login dan register, yang belum punya sesi untuk token CSRF.
Request tanpa header Origin (curl, klien non-browser) tidak rentan CSRF dan diteruskan.
"""

from urllib.parse import urlsplit

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import error_response

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class OriginCheckMiddleware:
    def __init__(self, app: ASGIApp, allowed_origins: list[str]) -> None:
        self.app = app
        self.allowed = set(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in _SAFE_METHODS:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin", b"").decode("latin-1")
            host = headers.get(b"host", b"").decode("latin-1")
            if origin and origin not in self.allowed and urlsplit(origin).netloc != host:
                response = error_response(403, "origin_not_allowed", "Origin tidak diizinkan.")
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
