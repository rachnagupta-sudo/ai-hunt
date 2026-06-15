"""SecurityHeadersMiddleware — NFR-6 baseline.

Hits a couple of unrelated routes to confirm the middleware applies on
every response (not just one path) and across response codes (200, 401,
422). HSTS is gated on env=prod; tested separately.
"""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("ENV", "test")

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.main import create_app

    app = create_app()
    yield TestClient(app)


def _assert_baseline(headers: dict[str, str]) -> None:
    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("x-frame-options") == "DENY"
    assert headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "permissions-policy" in headers
    assert headers.get("cross-origin-opener-policy") == "same-origin"
    assert headers.get("cross-origin-resource-policy") == "same-site"
    assert headers.get("x-permitted-cross-domain-policies") == "none"


def test_baseline_headers_on_200(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert resp.status_code == 200
    _assert_baseline({k.lower(): v for k, v in resp.headers.items()})


def test_baseline_headers_on_401(client: TestClient) -> None:
    """Auth-gated route without a bearer — middleware still applies on
    error responses."""
    resp = client.get("/api/profiles/me")
    assert resp.status_code == 401
    _assert_baseline({k.lower(): v for k, v in resp.headers.items()})


def test_baseline_headers_on_422(client: TestClient) -> None:
    """Validation error — middleware still applies."""
    resp = client.get("/api/news?limit=999")
    assert resp.status_code in (401, 422)  # 401 if auth dep runs first
    _assert_baseline({k.lower(): v for k, v in resp.headers.items()})


def test_csp_present_and_sane(client: TestClient) -> None:
    resp = client.get("/healthz")
    csp = resp.headers.get("content-security-policy", "")
    assert "default-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "base-uri 'none'" in csp
    assert "form-action 'none'" in csp


def test_no_hsts_in_test_env(client: TestClient) -> None:
    """HSTS would lock localhost into HTTPS — must be off when env != prod."""
    resp = client.get("/healthz")
    assert "strict-transport-security" not in {k.lower() for k in resp.headers}


def test_hsts_present_in_prod_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENV", "prod")

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.main import create_app

    client = TestClient(create_app())
    resp = client.get("/healthz")
    hsts = resp.headers.get("strict-transport-security")
    assert hsts is not None
    assert "max-age=" in hsts
    assert "includeSubDomains" in hsts
    assert "preload" in hsts


def test_existing_header_not_overwritten(monkeypatch: pytest.MonkeyPatch) -> None:
    """If a route sets X-Frame-Options to something specific (e.g. for an
    embed surface), the middleware must respect it."""
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    from app.core.security_headers import SecurityHeadersMiddleware

    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/embed")
    def embed() -> JSONResponse:
        return JSONResponse(
            {"ok": True},
            headers={"X-Frame-Options": "SAMEORIGIN"},
        )

    resp = TestClient(app).get("/embed")
    assert resp.headers.get("x-frame-options") == "SAMEORIGIN"
    # Other baseline headers still applied.
    assert resp.headers.get("x-content-type-options") == "nosniff"
