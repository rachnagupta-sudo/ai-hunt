"""PUT /api/profiles/me — upsert profile.

Covers:
  - happy path: creates a profile, returns DTO
  - happy path: subsequent PUT replaces fields
  - lazy-materialize: brand-new Clerk user (no users row) succeeds because
    EnsuredCurrentUserDep ensures it
  - taxonomy validation:
      * unknown department → 422
      * role not under chosen department → 422
      * unknown task key → 422
      * unknown priority key → 422
      * empty tasks / empty priorities → 422
  - 401 without bearer
  - role="other" sentinel is accepted (free-text "Something else?" path)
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
from app.models.profile import Profile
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


def _token(private_key: Any, *, sub: str, email: str = "u@example.com") -> str:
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


def _valid_payload() -> dict[str, Any]:
    return {
        "department": "software_development",
        "role": "backend",
        "tasks": ["coding", "debugging", "code_review"],
        "priorities": ["save_time", "automation"],
    }


def test_put_creates_profile(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="u@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.put(
            "/api/profiles/me",
            json=_valid_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["department"] == "software_development"
    assert body["role"] == "backend"
    assert body["tasks"] == ["coding", "debugging", "code_review"]
    assert body["priorities"] == ["save_time", "automation"]

    with sf() as s:
        row = s.get(Profile, "user_1")
        assert row is not None
        assert row.role == "backend"


def test_put_replaces_existing_profile(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_1", email="u@example.com"))
        s.flush()
        s.add(
            Profile(
                user_id="user_1",
                department="marketing",
                role="content_marketer",
                tasks=["copywriting"],
                priorities=["save_time"],
            )
        )
        s.commit()

    token = _token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.put(
            "/api/profiles/me",
            json=_valid_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    with sf() as s:
        row = s.get(Profile, "user_1")
        assert row is not None
        assert row.department == "software_development"
        assert row.role == "backend"
        assert row.tasks == ["coding", "debugging", "code_review"]


def test_put_lazy_materializes_brand_new_user(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """No users row exists; the dep should ensure_user before the upsert so
    the FK doesn't fail."""
    fastapi_app, sf = app
    token = _token(rsa_keys[0], sub="user_brand_new", email="bn@example.com")
    with TestClient(fastapi_app) as client:
        resp = client.put(
            "/api/profiles/me",
            json=_valid_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    with sf() as s:
        assert s.get(User, "user_brand_new") is not None
        assert s.get(Profile, "user_brand_new") is not None


def test_put_role_other_sentinel_accepted(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, _ = app
    token = _token(rsa_keys[0], sub="user_o", email="o@example.com")
    payload = _valid_payload() | {"role": "other"}
    with TestClient(fastapi_app) as client:
        resp = client.put(
            "/api/profiles/me",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text


# ---------------------------------------------------------------------------
# Validation — every bad-input branch returns 422
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutate,description",
    [
        (lambda p: p | {"department": "not_a_real_department"}, "unknown department"),
        (lambda p: p | {"role": "marketer"}, "role not under chosen dept"),
        (lambda p: p | {"tasks": ["coding", "not_a_task"]}, "unknown task key"),
        (lambda p: p | {"priorities": ["not_a_priority"]}, "unknown priority key"),
        (lambda p: p | {"tasks": []}, "empty tasks"),
        (lambda p: p | {"priorities": []}, "empty priorities"),
        (lambda p: p | {"tasks": ["coding", "coding"]}, "duplicate tasks"),
    ],
)
def test_put_rejects_bad_payload(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
    mutate: Any,
    description: str,
) -> None:
    fastapi_app, _ = app
    token = _token(rsa_keys[0], sub="user_v", email="v@example.com")
    payload = mutate(_valid_payload())
    with TestClient(fastapi_app) as client:
        resp = client.put(
            "/api/profiles/me",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422, f"{description}: {resp.text}"


def test_put_requires_auth(app: tuple[FastAPI, sessionmaker[Session]]) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.put("/api/profiles/me", json=_valid_payload())
    assert resp.status_code == 401
