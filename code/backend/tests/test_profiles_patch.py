"""PATCH /api/profiles/me — partial update.

Covers:
  - 404 when no profile exists (PATCH never creates — that's PUT)
  - happy path: single-field patch updates only that field
  - happy path: department+role pair patched together
  - cross-field validation: patching `role` alone with one not under the
    existing department → 422
  - taxonomy validation: unknown task / priority → 422
  - empty body → 422
  - 401 without bearer
  - IDOR: caller B's PATCH cannot affect caller A's profile (uses JWT sub,
    never trusts request input)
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


def _token(private_key: Any, *, sub: str) -> str:
    now = int(time.time())
    return jwt.encode(
        {
            "sub": sub,
            "iss": "https://example.clerk.accounts.dev",
            "iat": now,
            "exp": now + 60,
            "email": "u@example.com",
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "kid-test"},
    )


def _seed_profile(sf: sessionmaker[Session], user_id: str = "user_1") -> None:
    with sf() as s:
        s.add(User(user_id=user_id, email=f"{user_id}@example.com"))
        s.flush()
        s.add(
            Profile(
                user_id=user_id,
                department="software_development",
                role="backend",
                tasks=["coding", "debugging", "code_review"],
                priorities=["save_time", "automation"],
            )
        )
        s.commit()


def test_patch_404_when_no_profile(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="user_x", email="x@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="user_x")
    with TestClient(fastapi_app) as client:
        resp = client.patch(
            "/api/profiles/me",
            json={"role": "frontend"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "profile_not_found"}


def test_patch_updates_single_field(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed_profile(sf)

    token = _token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.patch(
            "/api/profiles/me",
            json={"priorities": ["save_time", "team_collaboration"]},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    # Other fields unchanged
    assert body["department"] == "software_development"
    assert body["role"] == "backend"
    assert body["tasks"] == ["coding", "debugging", "code_review"]
    assert body["priorities"] == ["save_time", "team_collaboration"]


def test_patch_department_and_role_together(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed_profile(sf)

    token = _token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.patch(
            "/api/profiles/me",
            json={"department": "marketing", "role": "content_marketer"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["department"] == "marketing"
    assert body["role"] == "content_marketer"


def test_patch_role_alone_must_match_existing_department(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Existing dept = software_development. Patching role to a marketing
    role without also patching department should fail."""
    fastapi_app, sf = app
    _seed_profile(sf)

    token = _token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.patch(
            "/api/profiles/me",
            json={"role": "content_marketer"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422, resp.text


@pytest.mark.parametrize(
    "patch,description",
    [
        ({"department": "not_a_real_dept"}, "unknown department"),
        ({"tasks": ["coding", "not_a_task"]}, "unknown task"),
        ({"priorities": ["not_a_priority"]}, "unknown priority"),
        ({"tasks": []}, "empty tasks"),
        ({"priorities": []}, "empty priorities"),
        ({"tasks": ["coding", "coding"]}, "duplicate tasks"),
        ({}, "empty patch body"),
    ],
)
def test_patch_rejects_bad_patch(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
    patch: dict,
    description: str,
) -> None:
    fastapi_app, sf = app
    _seed_profile(sf)

    token = _token(rsa_keys[0], sub="user_1")
    with TestClient(fastapi_app) as client:
        resp = client.patch(
            "/api/profiles/me",
            json=patch,
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422, f"{description}: {resp.text}"


def test_patch_requires_auth(app: tuple[FastAPI, sessionmaker[Session]]) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.patch("/api/profiles/me", json={"role": "frontend"})
    assert resp.status_code == 401


def test_patch_idor_safe(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Caller B PATCHes /api/profiles/me with no profile of their own. They
    must NOT be able to mutate caller A's profile — the route ignores any
    user_id in the body and uses the JWT sub.
    """
    fastapi_app, sf = app
    _seed_profile(sf, user_id="user_a")
    with sf() as s:
        s.add(User(user_id="user_b", email="b@example.com"))
        s.commit()

    token_b = _token(rsa_keys[0], sub="user_b")
    with TestClient(fastapi_app) as client:
        # Even if the caller stuffs user_id in the body, the route ignores it.
        resp = client.patch(
            "/api/profiles/me",
            json={"user_id": "user_a", "role": "frontend"},
            headers={"Authorization": f"Bearer {token_b}"},
        )
    # Caller B has no profile; gets 404. Caller A's row is untouched.
    assert resp.status_code == 404

    with sf() as s:
        a = s.get(Profile, "user_a")
        assert a is not None
        assert a.role == "backend"  # unchanged
