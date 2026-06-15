"""Rate limiter tests — unit + integration through a FastAPI route."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.cache import Cache, InMemoryCache
from app.core.rate_limit import (
    check_rate_limit,
    client_ip,
    enforce_rate_limit,
    per_ip_per_minute,
)

# ---------------------------------------------------------------------------
# Unit — bucket math
# ---------------------------------------------------------------------------


def test_first_hit_under_limit_allowed() -> None:
    cache = InMemoryCache()
    r = check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=1000.0)
    assert r.allowed is True
    assert r.count == 1
    assert r.remaining == 2


def test_overrun_raises_via_enforce() -> None:
    cache = InMemoryCache()
    for _ in range(3):
        enforce_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=1000.0)

    with pytest.raises(Exception) as exc_info:
        enforce_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=1000.0)
    # FastAPI HTTPException carries status_code + detail.
    assert getattr(exc_info.value, "status_code", None) == 429
    assert getattr(exc_info.value, "detail", None) == "rate_limit_exceeded"


def test_check_returns_not_allowed_at_overrun() -> None:
    cache = InMemoryCache()
    for _ in range(3):
        check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=1000.0)
    r = check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=1000.0)
    assert r.allowed is False
    assert r.count == 4
    assert r.remaining == 0
    assert r.retry_after_seconds > 0


def test_window_rollover_resets_counter() -> None:
    cache = InMemoryCache()
    # Burn through the limit at t=0.
    for _ in range(3):
        check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=0.0)

    # Roll into a new bucket — fresh count.
    r = check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=60.5)
    assert r.allowed is True
    assert r.count == 1


def test_separate_idents_dont_share_bucket() -> None:
    cache = InMemoryCache()
    for _ in range(3):
        check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=0.0)
    r = check_rate_limit(cache, scope="test", ident="u2", limit=3, window_seconds=60, now=0.0)
    assert r.allowed is True
    assert r.count == 1


def test_separate_scopes_dont_share_bucket() -> None:
    cache = InMemoryCache()
    for _ in range(3):
        check_rate_limit(cache, scope="assistant", ident="u1", limit=3, window_seconds=60, now=0.0)
    r = check_rate_limit(cache, scope="auth", ident="u1", limit=3, window_seconds=60, now=0.0)
    assert r.allowed is True
    assert r.count == 1


def test_zero_limit_disables_check() -> None:
    """Misconfigured limit — log + fail open rather than block everyone."""
    cache = InMemoryCache()
    r = check_rate_limit(cache, scope="test", ident="u1", limit=0, window_seconds=60, now=0.0)
    assert r.allowed is True


def test_cache_unavailable_fails_open() -> None:
    """If incrby returns 0 (Redis down, swallowed by wrapper) we treat
    that as 'no signal' and let the request through. The cost-cap (NFR-14)
    is the safety net; rate-limiter is a comfort layer."""

    class DeadCache(InMemoryCache):
        def incrby(self, key: str, n: int = 1) -> int:
            return 0

    r = check_rate_limit(DeadCache(), scope="test", ident="u1", limit=3, window_seconds=60, now=0.0)
    assert r.allowed is True
    assert r.count == 0


def test_retry_after_reflects_window_remainder() -> None:
    cache = InMemoryCache()
    for _ in range(3):
        check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=10.0)
    r = check_rate_limit(cache, scope="test", ident="u1", limit=3, window_seconds=60, now=10.0)
    assert r.allowed is False
    # Window started at floor(10/60)*60 = 0; 60 - 10 = 50s left.
    assert r.retry_after_seconds == 50


# ---------------------------------------------------------------------------
# client_ip helper
# ---------------------------------------------------------------------------


def test_client_ip_uses_xff_leftmost() -> None:
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(b"x-forwarded-for", b"203.0.113.1, 10.0.0.1")],
        "client": ("10.0.0.5", 1234),
    }
    req = Request(scope)
    assert client_ip(req) == "203.0.113.1"


def test_client_ip_falls_back_to_request_client() -> None:
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [],
        "client": ("10.0.0.5", 1234),
    }
    req = Request(scope)
    assert client_ip(req) == "10.0.0.5"


def test_client_ip_unknown_when_no_signal() -> None:
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [],
        "client": None,
    }
    req = Request(scope)
    assert client_ip(req) == "unknown"


# ---------------------------------------------------------------------------
# Integration — per_ip_per_minute Depends factory through a real route
# ---------------------------------------------------------------------------


@pytest.fixture()
def integration_app(monkeypatch: pytest.MonkeyPatch) -> Generator[FastAPI, None, None]:
    from app.core.cache import get_cache, reset_cache
    from app.core.config import get_settings

    monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
    monkeypatch.delenv("UPSTASH_REDIS_REST_TOKEN", raising=False)
    get_settings.cache_clear()
    reset_cache()

    app = FastAPI()

    # Allow tests to override the cache via dep_overrides.
    cache_holder: dict[str, Cache] = {"cache": InMemoryCache()}

    def cache_dep() -> Cache:
        return cache_holder["cache"]

    app.dependency_overrides[get_cache] = cache_dep

    @app.post("/login", dependencies=[Depends(per_ip_per_minute("auth_test", 3))])
    def login() -> dict[str, str]:
        return {"status": "ok"}

    yield app
    reset_cache()


def test_per_ip_dep_429_after_limit(integration_app: FastAPI) -> None:
    client = TestClient(integration_app)
    headers = {"x-forwarded-for": "203.0.113.5"}
    for _ in range(3):
        r = client.post("/login", headers=headers)
        assert r.status_code == 200, r.text
    blocked = client.post("/login", headers=headers)
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "rate_limit_exceeded"}
    assert int(blocked.headers["retry-after"]) >= 1


def test_per_ip_dep_isolates_clients(integration_app: FastAPI) -> None:
    client = TestClient(integration_app)
    for _ in range(3):
        client.post("/login", headers={"x-forwarded-for": "203.0.113.5"})

    # Different IP — fresh budget.
    fresh = client.post("/login", headers={"x-forwarded-for": "203.0.113.6"})
    assert fresh.status_code == 200
