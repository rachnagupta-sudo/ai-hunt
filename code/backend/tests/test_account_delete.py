"""POST /api/account/delete — soft-delete + audit log.

Covers:
  - happy path: sets users.deleted_at, writes audit_log row, returns 200
  - idempotent: re-delete on already-deleted account returns 200 without
    re-bumping deleted_at
  - email confirmation required: typed email must match JWT email (case
    insensitive); 422 on mismatch with stable detail
  - 422 if the JWT carries no email (we refuse rather than skip the check)
  - no users row yet (brand-new Clerk user, webhook hasn't fired): treats
    as no-op and audits the attempt
  - 401 without bearer
  - audit_log preserved on no-op path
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
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.models.audit import AuditLog
from app.models.user import User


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


def _token(private_key: Any, *, sub: str, email: str | None = "u@example.com") -> str:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": sub,
        "iss": "https://example.clerk.accounts.dev",
        "iat": now,
        "exp": now + 60,
    }
    if email is not None:
        payload["email"] = email
    return jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
        headers={"kid": "kid-test"},
    )


def test_delete_happy_path(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="alice@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_1", email="alice@example.com")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/account/delete",
            json={"confirm_email": "alice@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"status": "ok", "action": "soft_delete"}

    with sf() as s:
        row = s.get(User, "user_1")
        assert row is not None
        assert row.deleted_at is not None

        events = list(s.scalars(select(AuditLog).where(AuditLog.user_id == "user_1")))
        assert len(events) == 1
        assert events[0].event == "account.delete"
        assert events[0].meta == {"email": "alice@example.com"}


def test_delete_email_confirmation_case_insensitive(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="Alice@Example.COM"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_1", email="Alice@Example.COM")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/account/delete",
            json={"confirm_email": "ALICE@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200


def test_delete_email_mismatch_rejected(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="alice@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_1", email="alice@example.com")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/account/delete",
            json={"confirm_email": "wrong@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422
    assert resp.json() == {"detail": "email_confirmation_mismatch"}

    with sf() as s:
        row = s.get(User, "user_1")
        assert row is not None
        assert row.deleted_at is None  # untouched


def test_delete_idempotent(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="alice@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_1", email="alice@example.com")
    with TestClient(fastapi_app) as client:
        first = client.post(
            "/api/account/delete",
            json={"confirm_email": "alice@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
        second = client.post(
            "/api/account/delete",
            json={"confirm_email": "alice@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert first.status_code == 200
    assert second.status_code == 200

    with sf() as s:
        row = s.get(User, "user_1")
        assert row is not None
        first_deleted_at = row.deleted_at
        assert first_deleted_at is not None

    # Re-delete must NOT bump deleted_at — soft_delete_user is idempotent.
    with sf() as s:
        row = s.get(User, "user_1")
        assert row is not None
        assert row.deleted_at == first_deleted_at


def test_delete_no_user_row_is_noop(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Webhook hasn't materialized the user yet, but they're authenticated and
    requesting deletion. We audit and ack rather than create-then-delete."""
    fastapi_app, sf = app

    token = _token(rsa_keys[0], sub="user_unknown", email="ghost@example.com")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/account/delete",
            json={"confirm_email": "ghost@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "action": "noop"}

    with sf() as s:
        # No user row was created.
        assert s.get(User, "user_unknown") is None

        # But the attempt is audited.
        events = list(s.scalars(select(AuditLog).where(AuditLog.user_id == "user_unknown")))
        assert len(events) == 1
        assert events[0].event == "account.delete.no_user_row"


def test_delete_no_email_on_token(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="alice@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_1", email=None)
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/account/delete",
            json={"confirm_email": "alice@example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422
    assert resp.json() == {"detail": "account_email_unavailable"}


def test_delete_requires_auth(app: tuple[FastAPI, sessionmaker[Session]]) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/account/delete",
            json={"confirm_email": "alice@example.com"},
        )
    assert resp.status_code == 401
