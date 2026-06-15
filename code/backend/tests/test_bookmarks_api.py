"""POST/DELETE/GET /api/bookmarks — end-to-end."""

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
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.models.bookmark import Bookmark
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

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn: object, _: object) -> None:  # pragma: no cover
        try:
            cur = dbapi_conn.cursor()  # type: ignore[attr-defined]
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
        except Exception:
            pass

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


def _seed(sf: sessionmaker[Session], *, user_id: str = "u1", slug: str = "cursor") -> None:
    with sf() as s:
        s.add(User(user_id=user_id, email=f"{user_id}@example.com"))
        s.flush()
        s.add(
            Tool(
                slug=slug,
                name=slug.title(),
                category="ide",
                description="An AI-first IDE.",
                pros=[],
                cons=[],
                pricing={"free": True},
                free_tier=True,
                roles=[],
                tasks=[],
                priorities=[],
                score_trust=85,
                score_productivity=90,
                score_ease=80,
                alternatives=[],
                website_url="https://cursor.com",
            )
        )
        s.commit()


def test_post_bookmark_creates_row(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/bookmarks",
            json={"tool_slug": "cursor"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["tool_slug"] == "cursor"
    assert body["name"] == "Cursor"
    assert "bookmarked_at" in body
    assert body["score_trust"] == 85

    with sf() as s:
        assert s.get(Bookmark, ("u1", "cursor")) is not None


def test_post_bookmark_idempotent(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        first = client.post(
            "/api/bookmarks",
            json={"tool_slug": "cursor"},
            headers={"Authorization": f"Bearer {token}"},
        )
        second = client.post(
            "/api/bookmarks",
            json={"tool_slug": "cursor"},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert first.status_code == 201
    assert second.status_code == 201
    # Original timestamp preserved.
    assert first.json()["bookmarked_at"] == second.json()["bookmarked_at"]


def test_post_bookmark_unknown_tool_404(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/bookmarks",
            json={"tool_slug": "nope"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "tool_not_found"}


def test_post_bookmark_lazy_materialises_user(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """No users row yet — EnsuredCurrentUserDep ensures it before the FK check."""
    fastapi_app, sf = app
    with sf() as s:
        s.add(
            Tool(
                slug="cursor",
                name="Cursor",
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

    token = _token(rsa_keys[0], sub="user_brand_new", email="bn@example.com")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/bookmarks",
            json={"tool_slug": "cursor"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201, resp.text
    with sf() as s:
        assert s.get(User, "user_brand_new") is not None
        assert s.get(Bookmark, ("user_brand_new", "cursor")) is not None


def test_delete_bookmark_removes_row(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)
    with sf() as s:
        s.add(Bookmark(user_id="u1", tool_slug="cursor"))
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.delete(
            "/api/bookmarks/cursor",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 204
    with sf() as s:
        assert s.get(Bookmark, ("u1", "cursor")) is None


def test_delete_bookmark_idempotent(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """SC-014's optimistic-undo: deleting an already-removed bookmark must
    succeed (204) so the FE's stale-state retry doesn't surface an error."""
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.delete(
            "/api/bookmarks/cursor",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 204


def test_get_bookmarks_empty(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/bookmarks",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json() == {"items": [], "count": 0}


def test_get_bookmarks_returns_recency_sorted(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)
    with sf() as s:
        s.add(
            Tool(
                slug="copilot",
                name="Copilot",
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

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        # Insert order: cursor first, then copilot. SC-014 default sort is
        # 'Recently saved' — newest first.
        client.post(
            "/api/bookmarks",
            json={"tool_slug": "cursor"},
            headers={"Authorization": f"Bearer {token}"},
        )
        time.sleep(0.01)
        client.post(
            "/api/bookmarks",
            json={"tool_slug": "copilot"},
            headers={"Authorization": f"Bearer {token}"},
        )
        resp = client.get(
            "/api/bookmarks",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 2
    slugs = [item["tool_slug"] for item in body["items"]]
    assert slugs == ["copilot", "cursor"]


def test_endpoints_require_auth(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        get_resp = client.get("/api/bookmarks")
        post_resp = client.post("/api/bookmarks", json={"tool_slug": "cursor"})
        del_resp = client.delete("/api/bookmarks/cursor")
    assert get_resp.status_code == 401
    assert post_resp.status_code == 401
    assert del_resp.status_code == 401


def test_idor_isolation(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Caller B can never see or mutate caller A's bookmarks."""
    fastapi_app, sf = app
    with sf() as s:
        s.add_all(
            [
                User(user_id="ua", email="a@example.com"),
                User(user_id="ub", email="b@example.com"),
                Tool(
                    slug="cursor",
                    name="Cursor",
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
                ),
            ]
        )
        s.flush()
        s.add(Bookmark(user_id="ua", tool_slug="cursor"))
        s.commit()

    token_b = _token(rsa_keys[0], sub="ub")
    with TestClient(fastapi_app) as client:
        # B sees an empty list.
        list_resp = client.get(
            "/api/bookmarks",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        # B's DELETE on cursor doesn't touch A's row (and 204s anyway).
        del_resp = client.delete(
            "/api/bookmarks/cursor",
            headers={"Authorization": f"Bearer {token_b}"},
        )

    assert list_resp.status_code == 200
    assert list_resp.json() == {"items": [], "count": 0}
    assert del_resp.status_code == 204

    with sf() as s:
        assert s.get(Bookmark, ("ua", "cursor")) is not None  # untouched


def test_post_validation_rejects_bad_slug(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)
    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/bookmarks",
            json={"tool_slug": ""},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422
