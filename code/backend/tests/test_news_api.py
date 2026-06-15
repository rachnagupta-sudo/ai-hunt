"""GET /api/news — TC-FUNC-015 surface."""

from __future__ import annotations

import os
import time
from collections.abc import Generator
from datetime import date, timedelta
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
from app.models.news import NewsItem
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


def _seed(sf: sessionmaker[Session], n: int) -> None:
    """Seed `n` news items, newest first by launched_date."""
    base = date(2026, 6, 13)
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        for i in range(n):
            s.add(
                NewsItem(
                    title=f"News #{i}",
                    summary="",
                    launched_date=base - timedelta(days=i),
                    source_url=f"https://example.com/n{i}",
                    useful_label="yes",
                )
            )
        s.commit()


def test_get_news_returns_reverse_chron(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, n=3)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/news",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert [i["title"] for i in body["items"]] == ["News #0", "News #1", "News #2"]


def test_get_news_card_shape(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, n=1)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        body = client.get(
            "/api/news",
            headers={"Authorization": f"Bearer {token}"},
        ).json()

    item = body["items"][0]
    for f in (
        "id",
        "title",
        "summary",
        "launched_date",
        "source_url",
        "useful_label",
        "tool_slug",
        "created_at",
    ):
        assert f in item
    assert item["useful_label"] == "yes"
    assert item["tool_slug"] is None


def test_get_news_pagination_via_cursor(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    _seed(sf, n=5)

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        page1 = client.get(
            "/api/news?limit=2",
            headers={"Authorization": f"Bearer {token}"},
        ).json()
        cursor = page1["next_cursor"]
        assert cursor is not None
        assert len(page1["items"]) == 2

        page2 = client.get(
            f"/api/news?limit=2&cursor={cursor}",
            headers={"Authorization": f"Bearer {token}"},
        ).json()
        assert len(page2["items"]) == 2

        page3 = client.get(
            f"/api/news?limit=2&cursor={page2['next_cursor']}",
            headers={"Authorization": f"Bearer {token}"},
        ).json()

    # Pages don't overlap.
    ids_1 = {i["id"] for i in page1["items"]}
    ids_2 = {i["id"] for i in page2["items"]}
    ids_3 = {i["id"] for i in page3["items"]}
    assert ids_1.isdisjoint(ids_2)
    assert ids_2.isdisjoint(ids_3)

    # Tail page returns the remaining row, and next_cursor is null.
    assert len(page3["items"]) == 1
    assert page3["next_cursor"] is None


def test_get_news_empty_returns_empty_array(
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
            "/api/news",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json() == {"items": [], "next_cursor": None}


def test_get_news_invalid_limit_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, _ = app
    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        too_low = client.get(
            "/api/news?limit=0",
            headers={"Authorization": f"Bearer {token}"},
        )
        too_high = client.get(
            "/api/news?limit=999",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert too_low.status_code == 422
    assert too_high.status_code == 422


def test_get_news_invalid_cursor_422(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, _ = app
    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/news?cursor=0",  # ge=1 enforced
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 422


def test_get_news_requires_auth(
    app: tuple[FastAPI, sessionmaker[Session]],
) -> None:
    fastapi_app, _ = app
    with TestClient(fastapi_app) as client:
        resp = client.get("/api/news")
    assert resp.status_code == 401
