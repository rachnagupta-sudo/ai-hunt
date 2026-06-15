"""GET /api/profiles/me — read the caller's profile.

Covers:
  - 404 when the user has never completed onboarding (the FE uses this to
    redirect into /onboarding)
  - 200 with the full DTO when a profile exists
  - 401 without a Bearer token — the dep chain rejects unauthenticated calls
"""

from __future__ import annotations

import os
import time
from collections.abc import Generator
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.models.profile import Profile  # noqa: F401  (registers on metadata)
from app.models.user import User  # noqa: F401


@pytest.fixture()
def session_factory() -> Generator[sessionmaker[Session], None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    yield SessionLocal
    engine.dispose()


@pytest.fixture()
def rsa_keys() -> tuple[Any, Any]:
    pk = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return pk, pk.public_key()


@pytest.fixture()
def app(
    monkeypatch: pytest.MonkeyPatch,
    rsa_keys: tuple[Any, Any],
    session_factory: sessionmaker[Session],
) -> Generator[tuple[FastAPI, sessionmaker[Session]], None, None]:
    monkeypatch.setenv("CLERK_JWKS_URL", "https://example.clerk.accounts.dev/.well-known/jwks.json")
    monkeypatch.setenv("CLERK_ISSUER", "https://example.clerk.accounts.dev")
    for k in list(os.environ):
        if k.startswith("CLERK_") and k not in ("CLERK_JWKS_URL", "CLERK_ISSUER"):
            monkeypatch.delenv(k, raising=False)

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.core import auth

    auth._jwks_cache._seed(  # noqa: SLF001
        url=get_settings().clerk_jwks_url,
        keys={"kid-test": rsa_keys[1]},
    )

    from app.main import create_app

    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        s = session_factory()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_get_db
    yield app, session_factory
    app.dependency_overrides.clear()


def _make_token(private_key: Any, *, sub: str, email: str = "u@example.com") -> str:
    now = int(time.time())
    return jwt.encode(
        {
            "sub": sub,
            "iss": "https://example.clerk.accounts.dev",
            "iat": now,
            "exp": now + 60,
            "email": email,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "kid-test"},
    )


def test_get_me_404_when_no_profile(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, session_factory = app
    with session_factory() as s:
        s.add(User(user_id="user_1", email="u@example.com"))
        s.commit()

    token = _make_token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/profiles/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 404
    assert resp.json() == {"detail": "profile_not_found"}


def test_get_me_returns_profile_when_present(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, session_factory = app
    with session_factory() as s:
        s.add(User(user_id="user_2", email="u2@example.com"))
        s.flush()
        s.add(
            Profile(
                user_id="user_2",
                department="software_development",
                role="backend",
                tasks=["coding", "debugging", "code_review"],
                priorities=["save_time", "automation"],
            )
        )
        s.commit()

    token = _make_token(rsa_keys[0], sub="user_2")
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/profiles/me", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["user_id"] == "user_2"
    assert body["department"] == "software_development"
    assert body["role"] == "backend"
    assert body["tasks"] == ["coding", "debugging", "code_review"]
    assert body["priorities"] == ["save_time", "automation"]
    assert "updated_at" in body


def test_get_me_requires_auth(app: tuple[FastAPI, sessionmaker[Session]]) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/profiles/me")
    assert resp.status_code == 401


def test_get_me_scoped_to_caller(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Caller A's profile must not leak to caller B (IDOR sanity check)."""
    fastapi_app, session_factory = app
    with session_factory() as s:
        s.add_all(
            [
                User(user_id="user_a", email="a@example.com"),
                User(user_id="user_b", email="b@example.com"),
            ]
        )
        s.flush()
        s.add(
            Profile(
                user_id="user_a",
                department="marketing",
                role="content_marketer",
                tasks=["copywriting", "research", "writing_blog_posts"],
                priorities=["save_time"],
            )
        )
        s.commit()

    token_b = _make_token(rsa_keys[0], sub="user_b")
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/profiles/me", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.status_code == 404
