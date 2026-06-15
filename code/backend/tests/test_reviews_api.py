"""POST /api/reviews + GET /api/reviews — TC-FUNC-013, TC-NEG-012,
TC-FUNC-035, TC-NEG-018 surface."""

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
from app.models.review import Review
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
    from app.moderation import reset_cache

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


def _seed(sf: sessionmaker[Session], slug: str = "cursor") -> None:
    with sf() as s:
        s.add(User(user_id="u1", email="u1@example.com"))
        s.flush()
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


def _good_payload(**override: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "tool_slug": "cursor",
        "stars": 5,
        "text": "This tool genuinely saved me hours every week, well worth it.",
        "productivity_gain_hours": 4,
    }
    base.update(override)
    return base


def test_post_review_creates_row(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["user_id"] == "u1"
    assert body["tool_slug"] == "cursor"
    assert body["stars"] == 5
    assert body["productivity_gain_hours"] == 4
    assert "id" in body and "created_at" in body

    with sf() as s:
        rows = s.query(Review).all()
        assert len(rows) == 1
        assert rows[0].hidden is False


def test_post_review_lazy_materialises_user(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """First review from a brand-new Clerk user before user.created fires."""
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

    token = _token(rsa_keys[0], sub="user_brand_new")
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201, resp.text
    with sf() as s:
        assert s.get(User, "user_brand_new") is not None


def test_post_review_unknown_tool_404(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u1@example.com"))
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(tool_slug="not_a_tool"),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "tool_not_found"}


def test_post_review_text_too_short_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(text="too short"),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


def test_post_review_text_whitespace_only_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """20 spaces should fail the strip-content check (BR-9)."""
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(text=" " * 30),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


def test_post_review_text_too_long_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """SC-016 enforces a 500-char ceiling (TC-FUNC-035b in the brief notes)."""
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(text="x" * 501),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


@pytest.mark.parametrize("stars", [0, 6, -1, 100])
def test_post_review_rejects_out_of_range_stars(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
    stars: int,
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(stars=stars),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


def test_post_review_rejects_negative_productivity(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(productivity_gain_hours=-3),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


def test_post_review_banned_word_rejected(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """BR-9 banned-word filter."""
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(
                text="This product is total spam and I would not recommend it.",
            ),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422
    assert resp.json() == {"detail": "banned_word_in_review"}

    with sf() as s:
        assert s.query(Review).count() == 0


def test_post_review_banned_word_match_is_whole_word(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Substring matches like 'spammable' shouldn't trigger 'spam'."""
    fastapi_app, sf = app
    _seed(sf)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=_good_payload(
                text="It feels reassuringly classified, not spammable at all.",
            ),
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201, resp.text


def test_post_review_optional_productivity_omitted(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)

    payload = _good_payload()
    payload.pop("productivity_gain_hours")

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.post(
            "/api/reviews",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 201, resp.text
    assert resp.json()["productivity_gain_hours"] is None


def test_get_reviews_returns_visible_only(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Hidden=true rows must NOT appear in the public list."""
    fastapi_app, sf = app
    _seed(sf)
    with sf() as s:
        s.add(
            Review(
                user_id="u1",
                tool_slug="cursor",
                stars=5,
                text="Visible review with enough chars.",
                hidden=False,
            )
        )
        s.add(
            Review(
                user_id="u1",
                tool_slug="cursor",
                stars=1,
                text="Moderated row that must be filtered out.",
                hidden=True,
            )
        )
        s.commit()

    with TestClient(fastapi_app) as client:
        resp = client.get("/api/reviews?tool_slug=cursor")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 1
    assert body["items"][0]["stars"] == 5


def test_get_reviews_recency_sorted(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Sort key is created_at DESC. SQLite's CURRENT_TIMESTAMP is
    second-precision so we can't rely on rapid sequential inserts; seed
    rows with explicit timestamps to test the ordering."""
    fastapi_app, sf = app
    _seed(sf)
    from datetime import UTC, datetime, timedelta

    base = datetime.now(UTC) - timedelta(hours=1)
    with sf() as s:
        s.add(
            Review(
                user_id="u1",
                tool_slug="cursor",
                stars=5,
                text="Older review with sufficient length here.",
                created_at=base,
            )
        )
        s.add(
            Review(
                user_id="u1",
                tool_slug="cursor",
                stars=4,
                text="Newer review, also long enough to count.",
                created_at=base + timedelta(minutes=30),
            )
        )
        s.commit()

    with TestClient(fastapi_app) as client:
        resp = client.get("/api/reviews?tool_slug=cursor")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert items[0]["stars"] == 4  # newest first
    assert items[1]["stars"] == 5


def test_get_reviews_pagination(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf)
    with sf() as s:
        for i in range(5):
            s.add(
                Review(
                    user_id="u1",
                    tool_slug="cursor",
                    stars=(i % 5) + 1,
                    text=f"Review number {i} with more than twenty chars in body.",
                )
            )
        s.commit()

    with TestClient(fastapi_app) as client:
        page1 = client.get("/api/reviews?tool_slug=cursor&limit=2&offset=0").json()
        page2 = client.get("/api/reviews?tool_slug=cursor&limit=2&offset=2").json()
    assert page1["count"] == 2
    assert page2["count"] == 2
    assert {r["id"] for r in page1["items"]}.isdisjoint({r["id"] for r in page2["items"]})


def test_get_reviews_invalid_limit_422(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        too_low = client.get("/api/reviews?tool_slug=cursor&limit=0")
        too_high = client.get("/api/reviews?tool_slug=cursor&limit=999")
    assert too_low.status_code == 422
    assert too_high.status_code == 422


def test_post_review_requires_auth(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.post("/api/reviews", json=_good_payload())
    assert resp.status_code == 401
