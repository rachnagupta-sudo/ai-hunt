"""GET /api/compare — TC-FUNC-009 / TC-NEG-009 surface.

Validates the 2..4 cardinality and order-preservation contract that
SC-009's column layout depends on.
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
from app.models.tool import Tool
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
    SL = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    yield SL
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
        if k.startswith(("CLERK_", "UPSTASH_")) and k not in (
            "CLERK_JWKS_URL",
            "CLERK_ISSUER",
        ):
            monkeypatch.delenv(k, raising=False)

    from app.core import auth
    from app.core.config import get_settings

    get_settings.cache_clear()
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


def _token(private_key: Any) -> str:
    now = int(time.time())
    return jwt.encode(
        {
            "sub": "u1",
            "iss": "https://example.clerk.accounts.dev",
            "iat": now,
            "exp": now + 60,
            "email": "u@example.com",
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "kid-test"},
    )


def _seed(sf: sessionmaker[Session], slugs: list[str]) -> None:
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.flush()
        for slug in slugs:
            s.add(
                Tool(
                    slug=slug,
                    name=slug.title(),
                    category="ide",
                    description="",
                    pros=[],
                    cons=[],
                    pricing={},
                    free_tier=False,
                    roles=[],
                    tasks=[],
                    priorities=[],
                    score_trust=0,
                    score_productivity=0,
                    score_ease=0,
                    alternatives=[],
                    website_url="",
                )
            )
        s.commit()


def test_compare_two_slugs(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, ["cursor", "copilot"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare?slugs=cursor,copilot",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert [c["slug"] for c in body["items"]] == ["cursor", "copilot"]
    assert body["missing"] == []


def test_compare_four_slugs_preserves_order(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, ["a", "b", "c", "d"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        # Request in a deliberately different order.
        resp = client.get(
            "/api/compare?slugs=d,b,a,c",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert [c["slug"] for c in resp.json()["items"]] == ["d", "b", "a", "c"]


def test_compare_one_slug_is_too_few(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, ["cursor"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare?slugs=cursor",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422
    assert "at least 2" in resp.json()["detail"]


def test_compare_five_slugs_is_too_many(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, ["a", "b", "c", "d", "e"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare?slugs=a,b,c,d,e",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422
    assert "at most 4" in resp.json()["detail"]


def test_compare_dedupes_repeated_slugs(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """slugs=a,a counts as 1 unique → 422 (below the floor)."""
    fastapi_app, sf = app
    _seed(sf, ["a"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare?slugs=a,a",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


def test_compare_unknown_slug_surfaces_in_missing(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Stale bookmark / retracted tool: surface in `missing`, don't 404 the
    whole comparison."""
    fastapi_app, sf = app
    _seed(sf, ["cursor"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare?slugs=cursor,not_a_tool",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert [c["slug"] for c in body["items"]] == ["cursor"]
    assert body["missing"] == ["not_a_tool"]


def test_compare_handles_whitespace_and_empty_entries(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, ["cursor", "copilot"])

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare?slugs= cursor , , copilot ",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert [c["slug"] for c in resp.json()["items"]] == ["cursor", "copilot"]


def test_compare_missing_slugs_param_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, _ = app
    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/compare",
            headers={"Authorization": f"Bearer {token}"},
        )
    # FastAPI returns 422 when a required query param is missing.
    assert resp.status_code == 422


def test_compare_requires_auth(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/compare?slugs=a,b")
    assert resp.status_code == 401
