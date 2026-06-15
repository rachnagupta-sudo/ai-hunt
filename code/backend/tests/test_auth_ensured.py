"""End-to-end test for the EnsuredCurrentUserDep dependency.

A brand-new Clerk user can hit the API before the user.created webhook fires
— the dependency must lazily materialize the row from the verified token so
the next DB write doesn't FK-fail.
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
from app.models.user import User  # noqa: F401  (registers on Base.metadata)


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
def configured_app(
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

    from fastapi import Depends

    from app.core.auth import CurrentUser, ensured_current_user
    from app.main import create_app

    app = create_app()
    _ensured_dep = Depends(ensured_current_user)

    @app.get("/api/_test/whoami")
    def whoami(user: CurrentUser = _ensured_dep) -> dict[str, str | None]:
        return {"user_id": user.user_id, "email": user.email}

    def _override_get_db() -> Generator[Session, None, None]:
        s = session_factory()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_get_db
    yield app, session_factory
    app.dependency_overrides.clear()


def _make_token(
    private_key: Any,
    *,
    sub: str,
    email: str,
    iss: str = "https://example.clerk.accounts.dev",
    kid: str = "kid-test",
) -> str:
    now = int(time.time())
    return jwt.encode(
        {"sub": sub, "iss": iss, "iat": now, "exp": now + 60, "email": email},
        private_key,
        algorithm="RS256",
        headers={"kid": kid},
    )


def test_ensured_dep_materializes_brand_new_user(
    configured_app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    app, session_factory = configured_app
    token = _make_token(rsa_keys[0], sub="user_brand_new", email="bn@example.com")

    with TestClient(app) as client:
        resp = client.get("/api/_test/whoami", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200, resp.text
    assert resp.json() == {"user_id": "user_brand_new", "email": "bn@example.com"}

    # Row exists in the DB even though the webhook never fired.
    with session_factory() as s:
        row = s.get(User, "user_brand_new")
        assert row is not None
        assert row.email == "bn@example.com"
        assert row.deleted_at is None


def test_ensured_dep_updates_email_for_existing_user(
    configured_app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    app, session_factory = configured_app

    with session_factory() as s:
        s.add(User(user_id="user_existing", email="old@example.com"))
        s.commit()

    token = _make_token(rsa_keys[0], sub="user_existing", email="new@example.com")
    with TestClient(app) as client:
        resp = client.get("/api/_test/whoami", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200

    with session_factory() as s:
        row = s.get(User, "user_existing")
        assert row is not None
        assert row.email == "new@example.com"
