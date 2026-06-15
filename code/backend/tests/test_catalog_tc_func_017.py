"""TC-FUNC-017 — catalog seeded from JSON is queryable end-to-end.

The story's spirit (E03-Th01-S01): given a freshly-migrated DB, running
the seed pipeline must produce rows that GET /api/tools/{slug} can
retrieve. This file glues the seed loader (T03) to the detail endpoint
(T05) under one TC tag so /test-run-ingest reports TC-FUNC-017 coverage
in one place.

Existing per-module suites already cover each component in isolation:
  - test_seed_pipeline.py — tools.seed + taxonomy.seed in isolation
  - test_tools_api.py     — GET /api/tools/{slug} with hand-built rows

This adds the seam test that runs them together, which is the actual
acceptance ('python -m app.seed upserts tools + taxonomy on each
deploy' → catalogue queryable).
"""

from __future__ import annotations

import os
import time
from collections.abc import Generator
from pathlib import Path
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
        if k.startswith(("CLERK_", "UPSTASH_")) and k not in ("CLERK_JWKS_URL", "CLERK_ISSUER"):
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


@pytest.mark.tc("TC-FUNC-017")
def test_seeded_tool_is_retrievable_by_slug(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Run the seed loader against the in-tree fixture, then assert each
    seeded tool is queryable through GET /api/tools/{slug} with the full
    DTO populated end-to-end."""
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    from app.seed.tools import seed

    with sf() as s:
        n = seed(session=s)
        s.commit()

    assert n >= 2  # in-tree stub fixture

    token = _token(rsa_keys[0])
    auth_h = {"Authorization": f"Bearer {token}"}

    with TestClient(fastapi_app) as client:
        cursor = client.get("/api/tools/cursor", headers=auth_h)
        copilot = client.get("/api/tools/copilot", headers=auth_h)

    assert cursor.status_code == 200, cursor.text
    body = cursor.json()
    # Editorial fields from data/tools.json round-trip through the DB
    # to the API.
    assert body["slug"] == "cursor"
    assert body["name"] == "Cursor"
    assert body["category"] == "ide"
    assert "fast tab-completion" in body["pros"]
    assert body["pricing"] == {"free": True, "pro_usd_month": 20}
    assert body["score_trust"] == 88
    assert body["visibility_tier"] == "standard"
    # The seed wrote `alternatives: ["copilot", "windsurf"]`. Copilot is
    # also seeded so it resolves; windsurf isn't, and the detail route
    # silently drops unresolvable alts (per its docstring) — so we only
    # see copilot in the response's alternatives list.
    alt_slugs = [a["slug"] for a in body["alternatives"]]
    assert "copilot" in alt_slugs

    assert copilot.status_code == 200, copilot.text
    assert copilot.json()["slug"] == "copilot"


@pytest.mark.tc("TC-FUNC-017")
def test_unknown_slug_after_seed_returns_404(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    from app.seed.tools import seed

    with sf() as s:
        seed(session=s)
        s.commit()

    token = _token(rsa_keys[0])
    with TestClient(fastapi_app) as client:
        resp = client.get(
            "/api/tools/not-a-real-tool",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 404
    assert resp.json() == {"detail": "tool_not_found"}


@pytest.mark.tc("TC-FUNC-017")
def test_seed_idempotent_no_duplicate_rows(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
) -> None:
    """Re-deploying must not produce duplicate catalog rows. Two seed
    runs followed by a query returns the SAME tool, not a multiplied one."""
    fastapi_app, sf = app
    from app.models.tool import Tool

    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    from app.seed.tools import seed

    with sf() as s:
        seed(session=s)
        s.commit()
    with sf() as s:
        seed(session=s)
        s.commit()

    with sf() as s:
        rows = s.query(Tool).filter(Tool.slug == "cursor").all()
        assert len(rows) == 1


@pytest.mark.tc("TC-FUNC-017")
def test_seed_updates_in_place_on_editorial_change(
    app: tuple[FastAPI, sessionmaker[Session]],
    rsa_keys: tuple[Any, Any],
    tmp_path: Path,
) -> None:
    """Editorial bumps a trust score in tools.json → next deploy reflects
    it through the API. This proves the seed-then-API path is responsive
    to editorial edits without a manual migration."""
    fastapi_app, sf = app
    with sf() as s:
        s.add(User(user_id="u1", email="u@example.com"))
        s.commit()

    import json

    from app.seed.tools import seed

    fixture = tmp_path / "tools.json"

    def _write(score: int) -> None:
        fixture.write_text(
            json.dumps(
                {
                    "items": [
                        {
                            "slug": "cursor",
                            "name": "Cursor",
                            "category": "ide",
                            "description": "AI-first code editor.",
                            "pros": ["fast"],
                            "cons": [],
                            "pricing": {"free": True},
                            "free_tier": True,
                            "roles": ["backend"],
                            "tasks": ["coding"],
                            "priorities": ["faster_coding"],
                            "score_trust": score,
                            "score_productivity": 80,
                            "score_ease": 80,
                            "alternatives": [],
                            "website_url": "",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

    _write(70)
    with sf() as s:
        seed(session=s, path=fixture)
        s.commit()

    token = _token(rsa_keys[0])
    auth_h = {"Authorization": f"Bearer {token}"}
    with TestClient(fastapi_app) as client:
        first = client.get("/api/tools/cursor", headers=auth_h)
        assert first.json()["score_trust"] == 70

    _write(95)
    with sf() as s:
        seed(session=s, path=fixture)
        s.commit()

    with TestClient(fastapi_app) as client:
        second = client.get("/api/tools/cursor", headers=auth_h)
        assert second.json()["score_trust"] == 95
