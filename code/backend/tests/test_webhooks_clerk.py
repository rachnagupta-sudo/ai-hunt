"""Clerk webhook receiver tests.

Use a real signing secret + svix.Webhook.sign() to forge valid (and invalid)
signatures, point the route at an in-memory SQLite DB via dependency
override, and assert the side-effects on the users table.
"""

from __future__ import annotations

import base64
import json
import os
import secrets
import time
from collections.abc import Generator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from svix.webhooks import Webhook

from app.db import Base, get_db
from app.models.user import User  # noqa: F401  (registers on Base.metadata)


def _generate_signing_secret() -> str:
    """Svix signing secrets are 'whsec_' + base64 of 24 random bytes."""
    return "whsec_" + base64.b64encode(secrets.token_bytes(24)).decode("ascii")


@pytest.fixture()
def signing_secret() -> str:
    return _generate_signing_secret()


@pytest.fixture()
def test_session() -> Generator[sessionmaker[Session], None, None]:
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
def client(
    monkeypatch: pytest.MonkeyPatch,
    signing_secret: str,
    test_session: sessionmaker[Session],
) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    monkeypatch.setenv("CLERK_WEBHOOK_SIGNING_SECRET", signing_secret)
    # Ensure no leftover Clerk JWT settings affect this test module.
    for k in list(os.environ):
        if k.startswith("CLERK_") and k != "CLERK_WEBHOOK_SIGNING_SECRET":
            monkeypatch.delenv(k, raising=False)

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.main import create_app

    app: FastAPI = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(app), test_session
    app.dependency_overrides.clear()


def _send(
    client: TestClient,
    *,
    secret: str,
    payload: dict[str, Any],
    msg_id: str = "msg_1",
    timestamp: int | None = None,
    bad_signature: bool = False,
) -> Any:
    body_str = json.dumps(payload)
    body = body_str.encode("utf-8")
    ts_int = timestamp if timestamp is not None else int(time.time())
    wh = Webhook(secret)
    sig = wh.sign(msg_id, datetime.fromtimestamp(ts_int, tz=UTC), body_str)
    ts = str(ts_int)
    if bad_signature:
        sig = sig[:-3] + "AAA"
    return client.post(
        "/api/webhooks/clerk",
        content=body,
        headers={
            "svix-id": msg_id,
            "svix-timestamp": ts,
            "svix-signature": sig,
            "content-type": "application/json",
        },
    )


def _user_created_payload(user_id: str = "user_abc", email: str = "alice@example.com") -> dict:
    return {
        "type": "user.created",
        "data": {
            "id": user_id,
            "primary_email_address_id": "idn_1",
            "email_addresses": [{"id": "idn_1", "email_address": email}],
        },
    }


def test_user_created_upserts_row(
    client: tuple[TestClient, sessionmaker[Session]],
    signing_secret: str,
) -> None:
    tc, SessionLocal = client
    resp = _send(tc, secret=signing_secret, payload=_user_created_payload())
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"status": "ok", "action": "upsert"}

    with SessionLocal() as s:
        row = s.get(User, "user_abc")
        assert row is not None
        assert row.email == "alice@example.com"
        assert row.deleted_at is None


def test_user_created_is_idempotent(
    client: tuple[TestClient, sessionmaker[Session]],
    signing_secret: str,
) -> None:
    tc, SessionLocal = client
    _send(tc, secret=signing_secret, payload=_user_created_payload(), msg_id="msg_a")
    resp = _send(
        tc,
        secret=signing_secret,
        payload=_user_created_payload(email="alice2@example.com"),
        msg_id="msg_b",
    )
    assert resp.status_code == 200
    with SessionLocal() as s:
        row = s.get(User, "user_abc")
        assert row is not None
        assert row.email == "alice2@example.com"


def test_user_deleted_soft_deletes(
    client: tuple[TestClient, sessionmaker[Session]],
    signing_secret: str,
) -> None:
    tc, SessionLocal = client
    _send(tc, secret=signing_secret, payload=_user_created_payload(), msg_id="msg_a")
    resp = _send(
        tc,
        secret=signing_secret,
        payload={"type": "user.deleted", "data": {"id": "user_abc"}},
        msg_id="msg_b",
    )
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "action": "soft_delete"}
    with SessionLocal() as s:
        row = s.get(User, "user_abc")
        assert row is not None
        assert row.deleted_at is not None


def test_user_deleted_unknown_user_acks(
    client: tuple[TestClient, sessionmaker[Session]],
    signing_secret: str,
) -> None:
    tc, _ = client
    resp = _send(
        tc,
        secret=signing_secret,
        payload={"type": "user.deleted", "data": {"id": "user_unknown"}},
        msg_id="msg_x",
    )
    # Soft delete on unknown user is a no-op — still 200 so Svix doesn't retry.
    assert resp.status_code == 200


def test_invalid_signature_is_rejected(
    client: tuple[TestClient, sessionmaker[Session]],
    signing_secret: str,
) -> None:
    tc, _ = client
    resp = _send(tc, secret=signing_secret, payload=_user_created_payload(), bad_signature=True)
    assert resp.status_code == 401


def test_missing_headers_is_rejected(
    client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    tc, _ = client
    resp = tc.post("/api/webhooks/clerk", json=_user_created_payload())
    assert resp.status_code == 401


def test_signature_from_wrong_secret_is_rejected(
    client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    tc, _ = client
    other_secret = _generate_signing_secret()
    resp = _send(tc, secret=other_secret, payload=_user_created_payload())
    assert resp.status_code == 401


def test_unknown_event_type_is_acked(
    client: tuple[TestClient, sessionmaker[Session]],
    signing_secret: str,
) -> None:
    tc, _ = client
    resp = _send(
        tc,
        secret=signing_secret,
        payload={"type": "session.created", "data": {"id": "sess_1"}},
    )
    assert resp.status_code == 200
    assert resp.json()["action"] == "ignored"


def test_unconfigured_secret_returns_503(
    monkeypatch: pytest.MonkeyPatch,
    test_session: sessionmaker[Session],
) -> None:
    monkeypatch.delenv("CLERK_WEBHOOK_SIGNING_SECRET", raising=False)

    from app.core.config import get_settings

    get_settings.cache_clear()

    from app.main import create_app

    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    tc = TestClient(app)
    resp = tc.post(
        "/api/webhooks/clerk",
        json={"type": "user.created", "data": {"id": "x"}},
        headers={"svix-id": "m", "svix-timestamp": "1", "svix-signature": "v1,abc"},
    )
    assert resp.status_code == 503
