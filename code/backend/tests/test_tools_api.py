"""GET /api/tools/{slug} — full tool detail (TC-FUNC-007 / TC-NEG-007 surface).

Tested in isolation with a session_factory fixture and Clerk JWT mocking,
matching the patterns in test_recommendations_api.py / test_bookmarks_api.py.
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


def _token(private_key: Any, *, sub: str = "u1") -> str:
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


def _add_tool(s: Session, **kw: Any) -> None:
    defaults: dict[str, Any] = {
        "name": kw.get("name", kw["slug"].title()),
        "category": "ide",
        "description": "",
        "pros": [],
        "cons": [],
        "pricing": {},
        "free_tier": False,
        "roles": [],
        "tasks": [],
        "priorities": [],
        "score_trust": 0,
        "score_productivity": 0,
        "score_ease": 0,
        "alternatives": [],
        "website_url": "",
    }
    defaults.update(kw)
    s.add(Tool(**defaults))


def test_get_tool_detail_returns_full_dto(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        _add_tool(
            s,
            slug="cursor",
            name="Cursor",
            category="ide",
            description="An AI-first IDE.",
            pros=["fast tab-complete", "deep context window", "free tier"],
            cons=["heavy paid tier"],
            pricing={"free": True, "pro_usd_month": 20},
            free_tier=True,
            roles=["frontend", "backend"],
            tasks=["coding", "debugging"],
            priorities=["faster_coding", "save_time"],
            score_trust=85,
            score_productivity=90,
            score_ease=80,
            alternatives=["copilot", "windsurf"],
            website_url="https://cursor.com",
            visibility_tier="standard",
        )
        _add_tool(s, slug="copilot", name="Copilot", category="ide", score_trust=88)
        _add_tool(s, slug="windsurf", name="Windsurf", category="ide", score_trust=82)
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/tools/cursor",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()

    # Top-level shape
    assert body["slug"] == "cursor"
    assert body["name"] == "Cursor"
    assert body["category"] == "ide"
    assert body["description"] == "An AI-first IDE."
    assert body["pros"] == ["fast tab-complete", "deep context window", "free tier"]
    assert body["cons"] == ["heavy paid tier"]
    assert body["pricing"] == {"free": True, "pro_usd_month": 20}
    assert body["free_tier"] is True
    assert body["roles"] == ["frontend", "backend"]
    assert body["tasks"] == ["coding", "debugging"]
    assert body["priorities"] == ["faster_coding", "save_time"]
    assert body["score_trust"] == 85
    assert body["score_productivity"] == 90
    assert body["score_ease"] == 80
    assert body["website_url"] == "https://cursor.com"
    assert body["visibility_tier"] == "standard"
    assert "updated_at" in body

    # Alternatives — order preserved from the Tool's editorial list.
    alts = body["alternatives"]
    assert [a["slug"] for a in alts] == ["copilot", "windsurf"]
    assert alts[0]["name"] == "Copilot"
    assert alts[0]["score_trust"] == 88


def test_get_tool_detail_unknown_slug_404(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/tools/nope",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "tool_not_found"}


def test_get_tool_detail_skips_unresolvable_alternatives(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """A retracted alternative slug must NOT 500 the detail page — drop it."""
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        _add_tool(
            s,
            slug="cursor",
            alternatives=["copilot", "deleted_tool", "windsurf"],
        )
        _add_tool(s, slug="copilot")
        _add_tool(s, slug="windsurf")
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/tools/cursor",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    alts = [a["slug"] for a in resp.json()["alternatives"]]
    assert alts == ["copilot", "windsurf"]


def test_get_tool_detail_empty_alternatives(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        _add_tool(s, slug="solo")
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/tools/solo",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json()["alternatives"] == []


def test_get_tool_detail_carries_overhyped_flag(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """SC-008 renders the Overhyped badge from this field."""
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        _add_tool(s, slug="hyped", visibility_tier="overhyped")
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/tools/hyped",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json()["visibility_tier"] == "overhyped"


def test_get_tool_detail_requires_auth(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/tools/cursor")
    assert resp.status_code == 401
