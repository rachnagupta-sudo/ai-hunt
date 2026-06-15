"""GET /api/recommendations — end-to-end."""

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


def _seed_user_with_profile(sf: sessionmaker[Session], user_id: str = "u1") -> None:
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


def _add_tool(s: Session, **kw: Any) -> None:
    defaults: dict[str, Any] = {
        "name": kw.get("name", kw["slug"].title()),
        "category": "ide",
        "description": "",
        "pros": [],
        "cons": [],
        "pricing": {"free": True},
        "free_tier": True,
        "roles": ["backend"],
        "tasks": ["coding"],
        "priorities": ["save_time"],
        "score_trust": 80,
        "score_productivity": 80,
        "score_ease": 80,
        "alternatives": [],
        "website_url": "",
    }
    defaults.update(kw)
    s.add(Tool(**defaults))


def test_recommendations_404_when_no_profile(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "profile_not_found"}


def test_recommendations_returns_top_and_rest(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed_user_with_profile(sf)
    with sf() as s:
        # Eight tools across enough categories to exercise variety dedupe.
        _add_tool(s, slug="cursor", category="ide", score_trust=95)
        _add_tool(s, slug="copilot", category="ide", score_trust=90)
        _add_tool(s, slug="windsurf", category="ide", score_trust=85)
        _add_tool(s, slug="linear", category="project_mgmt", roles=["backend"])
        _add_tool(s, slug="notion", category="notes", roles=["backend"])
        _add_tool(s, slug="figma", category="design", roles=["backend"])
        _add_tool(s, slug="vercel", category="hosting", roles=["backend"])
        _add_tool(s, slug="supabase", category="db", roles=["backend"])
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/recommendations?limit=6",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "top" in body and "rest" in body
    assert len(body["top"]) == 6
    # BR-7: at most one IDE in the top; the other two go to rest.
    top_cats = [c["category"] for c in body["top"]]
    assert top_cats.count("ide") == 1
    rest_slugs = {c["slug"] for c in body["rest"]}
    # Two of the IDE tools fell to rest (highest stayed up top).
    ides_in_rest = rest_slugs & {"cursor", "copilot", "windsurf"}
    assert len(ides_in_rest) == 2

    # Card shape sanity.
    card = body["top"][0]
    for field in (
        "slug",
        "name",
        "category",
        "score",
        "score_trust",
        "score_productivity",
        "score_ease",
        "free_tier",
        "pricing",
        "website_url",
    ):
        assert field in card
    assert 0.0 <= card["score"] <= 1.0


def test_recommendations_apply_spam_gate(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """A junk tool that scrapes by the prefilter on a single weak hit must
    still be excluded by SPAM_GATE."""
    fastapi_app, sf = app
    _seed_user_with_profile(sf)
    with sf() as s:
        _add_tool(s, slug="cursor", category="ide", score_trust=95)
        # Junk: priority hit only, awful editorial scores → score < 0.15
        _add_tool(
            s,
            slug="junk",
            category="randomcat",
            roles=["sales_manager"],
            tasks=["call_summaries"],
            priorities=["save_time"],
            score_trust=0,
            score_productivity=0,
            score_ease=0,
        )
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    body = resp.json()
    slugs = {c["slug"] for c in body["top"]} | {c["slug"] for c in body["rest"]}
    assert "junk" not in slugs


def test_recommendations_cache_hit_marks_cached_true(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed_user_with_profile(sf)
    with sf() as s:
        _add_tool(s, slug="cursor", category="ide", score_trust=95)
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        first = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {token}"},
        )
        second = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["cached"] is False
    assert second.json()["cached"] is True
    # Same payload modulo `cached` flag.
    a = first.json()
    b = second.json()
    a.pop("cached")
    b.pop("cached")
    assert a == b


def test_recommendations_limit_changes_cache_key(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Different `?limit=` values must not share a cache slot."""
    fastapi_app, sf = app
    _seed_user_with_profile(sf)
    with sf() as s:
        for i, cat in enumerate(["ide", "ide", "notes", "design", "db", "hosting", "pm", "search"]):
            _add_tool(s, slug=f"t{i}", category=cat, score_trust=80 - i)
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        six = client.get(
            "/api/recommendations?limit=6",
            headers={"Authorization": f"Bearer {token}"},
        ).json()
        # First /limit=8 is a fresh compute (different cache key) — must
        # show cached=False even though /limit=6 was just cached.
        eight = client.get(
            "/api/recommendations?limit=8",
            headers={"Authorization": f"Bearer {token}"},
        ).json()
    assert six["cached"] is False
    assert eight["cached"] is False
    assert len(six["top"]) <= 6
    assert len(eight["top"]) <= 8


def test_recommendations_invalid_limit_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed_user_with_profile(sf)
    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        too_low = client.get(
            "/api/recommendations?limit=0",
            headers={"Authorization": f"Bearer {token}"},
        )
        too_high = client.get(
            "/api/recommendations?limit=999",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert too_low.status_code == 422
    assert too_high.status_code == 422


def test_recommendations_requires_auth(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/recommendations")
    assert resp.status_code == 401


def test_recommendations_carries_visibility_tier(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """The Overhyped editorial flag (FR-20) must surface on the card so the
    FE can render the badge. Default 'standard' for unflagged tools."""
    fastapi_app, sf = app
    _seed_user_with_profile(sf)
    with sf() as s:
        _add_tool(s, slug="cursor", category="ide", score_trust=95)
        _add_tool(
            s,
            slug="hyped_ai",
            category="hype",
            visibility_tier="overhyped",
            score_trust=85,
        )
        s.commit()

    token = _token(rsa_keys[0], sub="u1")
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    body = resp.json()
    cards = {c["slug"]: c for c in body["top"] + body["rest"]}
    assert cards["cursor"]["visibility_tier"] == "standard"
    assert cards["hyped_ai"]["visibility_tier"] == "overhyped"


def test_recommendations_isolated_per_user(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Different users must not share cache slots."""
    fastapi_app, sf = app
    with sf() as s:
        s.add_all(
            [
                User(user_id="ua", email="a@example.com"),
                User(user_id="ub", email="b@example.com"),
            ]
        )
        s.flush()
        s.add(
            Profile(
                user_id="ua",
                department="software_development",
                role="backend",
                tasks=["coding"],
                priorities=["save_time"],
            )
        )
        s.add(
            Profile(
                user_id="ub",
                department="marketing",
                role="content_marketer",
                tasks=["copywriting", "writing_blog_posts"],
                priorities=["better_creativity"],
            )
        )
        s.flush()
        _add_tool(s, slug="cursor", category="ide", score_trust=95)
        _add_tool(
            s,
            slug="grammarly",
            category="writing",
            roles=["content_marketer"],
            tasks=["copywriting"],
            priorities=["better_creativity"],
            score_trust=90,
        )
        s.commit()

    with TestClient(fastapi_app) as client:
        a_token = _token(rsa_keys[0], sub="ua")
        b_token = _token(rsa_keys[0], sub="ub")

        a_body = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {a_token}"},
        ).json()
        b_body = client.get(
            "/api/recommendations",
            headers={"Authorization": f"Bearer {b_token}"},
        ).json()

    a_slugs = {c["slug"] for c in a_body["top"]}
    b_slugs = {c["slug"] for c in b_body["top"]}
    assert "cursor" in a_slugs
    assert "grammarly" in b_slugs
    # Cross-leakage check.
    assert "grammarly" not in a_slugs
    assert "cursor" not in b_slugs
