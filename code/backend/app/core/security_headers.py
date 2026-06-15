"""Security-headers middleware for FastAPI (NFR-6).

Sets a conservative baseline on every response:

  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: <small allowlist that disables risky features>
  Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
    (prod only — never force HSTS over http://localhost in dev)
  Content-Security-Policy: see _csp_value() — API-only baseline

The CSP is *narrow* on the API: there's no HTML output, so script-src,
style-src, etc. don't actually matter for browsers loading our endpoints
directly. We still set them as defence-in-depth in case Swagger UI / Redoc
ever surface a malicious URL.

The frontend's CSP lives in `code/frontend/next.config.mjs` headers() —
that's the one users actually load HTML through.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import Settings, get_settings

_BASELINE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": (
        "accelerometer=(), camera=(), geolocation=(), gyroscope=(), "
        "magnetometer=(), microphone=(), payment=(), usb=()"
    ),
    "X-Permitted-Cross-Domain-Policies": "none",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-site",
}

# HSTS only in prod. Skipping in dev/test means localhost http:// keeps
# working without browsers force-upgrading to https.
_HSTS_VALUE = "max-age=63072000; includeSubDomains; preload"


def _csp_value() -> str:
    """API-side CSP. Conservative defaults — the API only ever serves JSON
    and the auto-generated docs (Swagger / Redoc), so we don't need to
    accommodate inline scripts or third-party CDNs."""
    return "; ".join(
        [
            "default-src 'none'",
            "frame-ancestors 'none'",
            "base-uri 'none'",
            "form-action 'none'",
            # Swagger UI uses inline JS + CDN-hosted CSS; allow only what
            # FastAPI's bundled docs need.
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net",
            "img-src 'self' data: https://fastapi.tiangolo.com",
            "connect-src 'self'",
            "font-src 'self' data:",
        ]
    )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds the OWASP-baseline headers to every response.

    Don't override headers the application explicitly set — only fill in
    headers that aren't already present. (Lets a route opt out by setting
    its own value, e.g. `X-Frame-Options: SAMEORIGIN` on a future embed
    surface.)
    """

    def __init__(self, app, *, settings: Settings | None = None) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._settings = settings or get_settings()
        self._csp = _csp_value()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)

        for k, v in _BASELINE_HEADERS.items():
            response.headers.setdefault(k, v)

        response.headers.setdefault("Content-Security-Policy", self._csp)

        # HSTS only in prod (dev/test runs on http://localhost; forcing
        # HSTS would lock the browser into HTTPS for the whole local
        # domain).
        if self._settings.env == "prod":
            response.headers.setdefault("Strict-Transport-Security", _HSTS_VALUE)

        return response


__all__ = ["SecurityHeadersMiddleware"]
