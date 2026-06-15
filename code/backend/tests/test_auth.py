"""Clerk JWT verifier tests.

We sign tokens with an RSA keypair and seed the in-memory JWKS cache directly,
so these tests don't depend on Clerk being reachable.
"""

from __future__ import annotations

import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient


@pytest.fixture()
def rsa_keys() -> tuple[Any, Any]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


@pytest.fixture()
def configured_app(monkeypatch: pytest.MonkeyPatch, rsa_keys: tuple[Any, Any]) -> TestClient:
    monkeypatch.setenv("CLERK_JWKS_URL", "https://example.clerk.accounts.dev/.well-known/jwks.json")
    monkeypatch.setenv("CLERK_ISSUER", "https://example.clerk.accounts.dev")

    # Force settings + cache reset.
    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.core import auth

    auth._jwks_cache._seed(  # noqa: SLF001 — test seam
        url=get_settings().clerk_jwks_url,
        keys={"kid-test": rsa_keys[1]},
    )

    from app.main import create_app

    return TestClient(create_app())


def _make_token(
    private_key: Any,
    *,
    sub: str = "user_abc",
    email: str | None = "alice@example.com",
    iss: str = "https://example.clerk.accounts.dev",
    exp_offset: int = 60,
    kid: str = "kid-test",
    extra: dict[str, Any] | None = None,
) -> str:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": sub,
        "iss": iss,
        "iat": now,
        "exp": now + exp_offset,
    }
    if email is not None:
        payload["email"] = email
    if extra:
        payload.update(extra)
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": kid})


def test_me_requires_bearer(configured_app: TestClient) -> None:
    resp = configured_app.get("/api/me")
    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate", "").lower().startswith("bearer")


def test_me_accepts_valid_token(configured_app: TestClient, rsa_keys: tuple[Any, Any]) -> None:
    token = _make_token(rsa_keys[0])
    resp = configured_app.get(
        "/api/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"user_id": "user_abc", "email": "alice@example.com"}


def test_me_rejects_expired_token(configured_app: TestClient, rsa_keys: tuple[Any, Any]) -> None:
    token = _make_token(rsa_keys[0], exp_offset=-10)
    resp = configured_app.get(
        "/api/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 401
    assert "expired" in resp.json()["detail"].lower()


def test_me_rejects_wrong_issuer(configured_app: TestClient, rsa_keys: tuple[Any, Any]) -> None:
    token = _make_token(rsa_keys[0], iss="https://evil.example.com")
    resp = configured_app.get(
        "/api/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 401
    assert "issuer" in resp.json()["detail"].lower()


def test_me_rejects_unknown_kid(configured_app: TestClient, rsa_keys: tuple[Any, Any]) -> None:
    token = _make_token(rsa_keys[0], kid="kid-rotated-out")
    resp = configured_app.get(
        "/api/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    # Unknown kid forces a JWKS refresh, which actually hits Clerk and fails.
    # We accept either 401 (key still missing) or 503 (fetch failed).
    assert resp.status_code in (401, 503)


def test_me_rejects_bad_signature(configured_app: TestClient, rsa_keys: tuple[Any, Any]) -> None:
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = _make_token(other_key)  # signed by a key Clerk doesn't know
    resp = configured_app.get(
        "/api/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 401


def test_me_rejects_when_unconfigured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CLERK_JWKS_URL", raising=False)
    monkeypatch.delenv("CLERK_ISSUER", raising=False)

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.main import create_app

    client = TestClient(create_app())
    resp = client.get(
        "/api/me",
        headers={"Authorization": "Bearer fake.token.here"},
    )
    assert resp.status_code in (401, 503)
