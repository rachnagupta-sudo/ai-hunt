"""BR-10: profile edits trigger a re-rank by invalidating the per-user
recommendations cache. The cache wrapper is shared, so we exercise both
the helper directly AND the route integration end-to-end through the
recommendations endpoint."""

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

from app.core.cache import (
    InMemoryCache,
    invalidate_user_recommendations,
    recommendation_key_for_limit,
)
from app.db import Base, get_db
from app.models.profile import Profile
from app.models.tool import Tool
from app.models.user import User

# ---------------------------------------------------------------------------
# Unit — invalidate_user_recommendations()
# ---------------------------------------------------------------------------


def test_invalidate_drops_all_per_limit_keys() -> None:
    cache = InMemoryCache()
    # Stash a stale payload at every limit the route accepts.
    for limit in (1, 6, 12, 24):
        cache.set_json(
            recommendation_key_for_limit("user_a", limit),
            {"top": [], "rest": [], "cached": False},
            ttl=300,
        )

    deleted = invalidate_user_recommendations(cache, "user_a")
    assert deleted == 4  # only those four limits had entries

    for limit in (1, 6, 12, 24):
        assert cache.get_json(recommendation_key_for_limit("user_a", limit)) is None


def test_invalidate_only_touches_target_user() -> None:
    cache = InMemoryCache()
    cache.set_json(recommendation_key_for_limit("user_a", 6), {"x": 1}, ttl=300)
    cache.set_json(recommendation_key_for_limit("user_b", 6), {"x": 2}, ttl=300)

    invalidate_user_recommendations(cache, "user_a")

    assert cache.get_json(recommendation_key_for_limit("user_a", 6)) is None
    assert cache.get_json(recommendation_key_for_limit("user_b", 6)) == {"x": 2}


def test_invalidate_returns_zero_when_nothing_cached() -> None:
    assert invalidate_user_recommendations(InMemoryCache(), "user_a") == 0


# ---------------------------------------------------------------------------
# Integration — PUT and PATCH bust the cache; next GET recomputes
# ---------------------------------------------------------------------------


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
        if k.startswith(("CLERK_", "UPSTASH_")) and k not in ("CLERK_JWKS_URL", "CLERK_ISSUER"):
            monkeypatch.delenv(k, raising=False)

    from app.core import auth
    from app.core.cache import reset_cache
    from app.core.config import get_settings

    get_settings.cache_clear()
    reset_cache()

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
    reset_cache()


def _token(private_key: Any, *, sub: str = "u1") -> str:
    now = int(time.time())
    return jwt.encode(
        {
            "sub": sub,
            "iss": "https://example.clerk.accounts.dev",
            "iat": now,
            "exp": now + 60,
            "email": f"{sub}@example.com",
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "kid-test"},
    )


def _seed(sf: sessionmaker[Session]) -> None:
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.flush()
        s.add(
            Profile(
                user_id="u1",
                department="software_development",
                role="backend",
                tasks=["coding", "debugging"],
                priorities=["save_time"],
            )
        )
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
                roles=["backend"],
                tasks=["coding"],
                priorities=["save_time"],
                score_trust=80,
                score_productivity=80,
                score_ease=80,
                alternatives=[],
                website_url="",
            )
        )
        s.commit()


def _valid_put_payload() -> dict[str, Any]:
    return {
        "department": "software_development",
        "role": "frontend",
        "tasks": ["coding", "ui_design"],
        "priorities": ["faster_coding"],
    }


def test_patch_busts_recommendations_cache(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """End-to-end: warm the cache via GET → PATCH → next GET shows
    cached:false (recomputed)."""
    fastapi_app, sf = app
    _seed(sf)
    token = _token(rsa_keys[0])
    auth_h = {"Authorization": f"Bearer {token}"}

    with TestClient(fastapi_app) as client:
        first = client.get("/api/recommendations?limit=6", headers=auth_h)
        warm = client.get("/api/recommendations?limit=6", headers=auth_h)
        assert first.json()["cached"] is False
        assert warm.json()["cached"] is True

        patched = client.patch(
            "/api/profiles/me",
            json={"role": "frontend"},
            headers=auth_h,
        )
        assert patched.status_code == 200, patched.text

        cold = client.get("/api/recommendations?limit=6", headers=auth_h)
    assert cold.json()["cached"] is False  # recomputed, not stale


def test_put_busts_recommendations_cache(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)
    token = _token(rsa_keys[0])
    auth_h = {"Authorization": f"Bearer {token}"}

    with TestClient(fastapi_app) as client:
        client.get("/api/recommendations?limit=6", headers=auth_h)
        warm = client.get("/api/recommendations?limit=6", headers=auth_h)
        assert warm.json()["cached"] is True

        client.put("/api/profiles/me", json=_valid_put_payload(), headers=auth_h)

        cold = client.get("/api/recommendations?limit=6", headers=auth_h)
    assert cold.json()["cached"] is False


def test_invalidation_busts_every_limit(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Two different ?limit=N caches must BOTH go cold after the patch —
    BR-10 says re-rank, not re-rank only the limit you happen to ask for
    next."""
    fastapi_app, sf = app
    _seed(sf)
    token = _token(rsa_keys[0])
    auth_h = {"Authorization": f"Bearer {token}"}

    with TestClient(fastapi_app) as client:
        client.get("/api/recommendations?limit=6", headers=auth_h)
        client.get("/api/recommendations?limit=12", headers=auth_h)
        # Confirm both are warm before we patch.
        assert client.get("/api/recommendations?limit=6", headers=auth_h).json()["cached"] is True
        assert client.get("/api/recommendations?limit=12", headers=auth_h).json()["cached"] is True

        client.patch("/api/profiles/me", json={"role": "frontend"}, headers=auth_h)

        cold_6 = client.get("/api/recommendations?limit=6", headers=auth_h).json()
        cold_12 = client.get("/api/recommendations?limit=12", headers=auth_h).json()

    assert cold_6["cached"] is False
    assert cold_12["cached"] is False


def test_other_users_cache_untouched(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """User A's profile edit must NOT bust user B's cache — that would
    burn budget across the whole user set on every edit."""
    fastapi_app, sf = app
    _seed(sf)
    with sf() as s:
        s.add(User(user_id="u2", email="u2@example.com"))
        s.flush()
        s.add(
            Profile(
                user_id="u2",
                department="marketing",
                role="content_marketer",
                tasks=["copywriting"],
                priorities=["better_creativity"],
            )
        )
        s.commit()

    a_token = _token(rsa_keys[0], sub="u1")
    b_token = _token(rsa_keys[0], sub="u2")

    with TestClient(fastapi_app) as client:
        client.get("/api/recommendations?limit=6", headers={"Authorization": f"Bearer {b_token}"})
        b_warm = client.get(
            "/api/recommendations?limit=6", headers={"Authorization": f"Bearer {b_token}"}
        )
        assert b_warm.json()["cached"] is True

        # User A patches their own profile.
        client.patch(
            "/api/profiles/me",
            json={"role": "frontend"},
            headers={"Authorization": f"Bearer {a_token}"},
        )

        b_after = client.get(
            "/api/recommendations?limit=6", headers={"Authorization": f"Bearer {b_token}"}
        )

    # B's cache untouched.
    assert b_after.json()["cached"] is True
