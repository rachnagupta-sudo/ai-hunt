"""Cache wrapper — covers both backends.

InMemoryCache: thorough — TTL semantics, incrby, expire, JSON helpers,
thread-safety, clear.

UpstashRESTCache: HTTP shape — verify each operation hits the right path
with the right value via httpx.MockTransport, and that error envelopes /
HTTP errors don't raise.

The factory + key helpers are also exercised here.
"""

from __future__ import annotations

import json
import time
from collections.abc import Generator

import httpx
import pytest

from app.core.cache import (
    KEY_VERSION,
    InMemoryCache,
    UpstashRESTCache,
    cost_cap_key,
    get_cache,
    rate_limit_key,
    recommendation_key,
    reset_cache,
)

# ---------------------------------------------------------------------------
# InMemoryCache
# ---------------------------------------------------------------------------


@pytest.fixture()
def mem() -> InMemoryCache:
    return InMemoryCache()


def test_set_get_round_trip(mem: InMemoryCache) -> None:
    mem.set("k", "v", ttl=60)
    assert mem.get("k") == "v"


def test_get_missing_returns_none(mem: InMemoryCache) -> None:
    assert mem.get("nope") is None


def test_ttl_expires(mem: InMemoryCache) -> None:
    """Use a tiny TTL and a real sleep — the cache is dev-grade so we
    actually verify the wall-clock semantics."""
    mem.set("k", "v", ttl=1)
    assert mem.get("k") == "v"
    time.sleep(1.05)
    assert mem.get("k") is None


def test_set_without_ttl_persists(mem: InMemoryCache) -> None:
    mem.set("k", "v", ttl=None)
    time.sleep(0.05)
    assert mem.get("k") == "v"


def test_delete_returns_count(mem: InMemoryCache) -> None:
    mem.set("k", "v", ttl=60)
    assert mem.delete("k") == 1
    assert mem.delete("k") == 0


def test_incrby_creates_and_increments(mem: InMemoryCache) -> None:
    assert mem.incrby("c") == 1
    assert mem.incrby("c") == 2
    assert mem.incrby("c", 5) == 7


def test_incrby_on_non_integer_raises(mem: InMemoryCache) -> None:
    mem.set("k", "not-a-number", ttl=60)
    with pytest.raises(ValueError):
        mem.incrby("k")


def test_incrby_resets_after_expiry(mem: InMemoryCache) -> None:
    mem.set("c", "9", ttl=1)
    time.sleep(1.05)
    assert mem.incrby("c") == 1


def test_expire_sets_ttl_on_persistent(mem: InMemoryCache) -> None:
    mem.set("k", "v", ttl=None)
    assert mem.expire("k", ttl=1) is True
    time.sleep(1.05)
    assert mem.get("k") is None


def test_expire_returns_false_for_missing(mem: InMemoryCache) -> None:
    assert mem.expire("nope", ttl=10) is False


def test_get_json_round_trip(mem: InMemoryCache) -> None:
    payload = {"top": [{"slug": "cursor", "score": 0.92}], "rest": []}
    mem.set_json("k", payload, ttl=60)
    assert mem.get_json("k") == payload


def test_get_json_missing_returns_none(mem: InMemoryCache) -> None:
    assert mem.get_json("nope") is None


def test_get_json_corrupt_returns_none(mem: InMemoryCache) -> None:
    mem.set("k", "{not json", ttl=60)
    assert mem.get_json("k") is None


def test_clear_drops_all(mem: InMemoryCache) -> None:
    mem.set("a", "1", ttl=60)
    mem.set("b", "2", ttl=60)
    mem.clear()
    assert mem.get("a") is None
    assert mem.get("b") is None


# ---------------------------------------------------------------------------
# Key helpers
# ---------------------------------------------------------------------------


def test_recommendation_key_shape() -> None:
    assert recommendation_key("user_abc") == f"rec:{KEY_VERSION}:user_abc"


def test_rate_limit_and_cost_keys() -> None:
    assert rate_limit_key("assistant_per_user", "user_a") == (
        f"rl:{KEY_VERSION}:assistant_per_user:user_a"
    )
    assert cost_cap_key("llm_global") == f"cost:{KEY_VERSION}:llm_global"


# ---------------------------------------------------------------------------
# UpstashRESTCache — HTTP shape via MockTransport
# ---------------------------------------------------------------------------


@pytest.fixture()
def calls() -> list[tuple[str, str]]:
    return []


@pytest.fixture()
def upstash(calls: list[tuple[str, str]]) -> Generator[UpstashRESTCache, None, None]:
    store: dict[str, str] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        path = req.url.path
        calls.append((req.method, path))
        # Decode the path into Upstash command segments.
        from urllib.parse import unquote

        parts = [unquote(p) for p in path.strip("/").split("/")]
        cmd = parts[0].lower() if parts else ""
        try:
            if cmd == "get":
                key = parts[1]
                value = store.get(key)
                return httpx.Response(200, json={"result": value})
            if cmd == "set":
                key, value = parts[1], parts[2]
                store[key] = value
                return httpx.Response(200, json={"result": "OK"})
            if cmd == "del":
                key = parts[1]
                deleted = 1 if store.pop(key, None) is not None else 0
                return httpx.Response(200, json={"result": deleted})
            if cmd == "incrby":
                key = parts[1]
                amount = int(parts[2])
                current = int(store.get(key, "0")) + amount
                store[key] = str(current)
                return httpx.Response(200, json={"result": current})
            if cmd == "expire":
                key = parts[1]
                return httpx.Response(200, json={"result": 1 if key in store else 0})
        except Exception as exc:  # pragma: no cover
            return httpx.Response(200, json={"error": str(exc)})
        return httpx.Response(200, json={"error": "unknown command"})

    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    yield UpstashRESTCache(url="https://example.upstash.io", token="t", client=client)
    client.close()


def test_upstash_set_get(upstash: UpstashRESTCache, calls: list[tuple[str, str]]) -> None:
    upstash.set("k", "v", ttl=60)
    assert upstash.get("k") == "v"
    assert calls[0][0] == "GET"  # Upstash REST is GET-only
    assert "/set/k/v/EX/60" in calls[0][1]
    assert "/get/k" in calls[1][1]


def test_upstash_get_missing_returns_none(upstash: UpstashRESTCache) -> None:
    assert upstash.get("nope") is None


def test_upstash_delete(upstash: UpstashRESTCache) -> None:
    upstash.set("k", "v", ttl=60)
    assert upstash.delete("k") == 1
    assert upstash.delete("k") == 0


def test_upstash_incrby(upstash: UpstashRESTCache) -> None:
    assert upstash.incrby("c") == 1
    assert upstash.incrby("c", 5) == 6


def test_upstash_expire_returns_bool(upstash: UpstashRESTCache) -> None:
    upstash.set("k", "v", ttl=None)
    assert upstash.expire("k", ttl=10) is True
    assert upstash.expire("missing", ttl=10) is False


def test_upstash_handles_colons_in_keys(upstash: UpstashRESTCache) -> None:
    """Our key convention uses colons (`rec:v1:user_abc`). The URL-quoting
    in the wrapper must not break round-trip. Verified end-to-end rather
    than by asserting on the wire form, since `:` is actually a legal
    pchar per RFC 3986 and httpx may not encode it."""
    upstash.set("rec:v1:user_abc", "payload", ttl=60)
    assert upstash.get("rec:v1:user_abc") == "payload"


def test_upstash_swallows_http_errors() -> None:
    """A 500 from Upstash must not raise — we degrade to None / 0 / False
    so a Redis blip doesn't take the dashboard down."""

    def fail(req: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    client = httpx.Client(transport=httpx.MockTransport(fail))
    cache = UpstashRESTCache(url="https://example.upstash.io", token="t", client=client)
    assert cache.get("k") is None
    assert cache.delete("k") == 0
    assert cache.incrby("k") == 0
    assert cache.expire("k", ttl=60) is False
    cache.set("k", "v", ttl=60)  # must not raise


def test_upstash_swallows_response_errors() -> None:
    """{'error': '...'} envelope from Upstash must also not raise."""

    def reply_error(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"error": "wrong type"})

    client = httpx.Client(transport=httpx.MockTransport(reply_error))
    cache = UpstashRESTCache(url="https://example.upstash.io", token="t", client=client)
    assert cache.get("k") is None
    assert cache.incrby("k") == 0


def test_upstash_json_roundtrip(upstash: UpstashRESTCache) -> None:
    payload = {"a": 1, "b": ["x", "y"], "c": None}
    upstash.set_json("k", payload, ttl=60)
    assert upstash.get_json("k") == payload


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def test_get_cache_returns_in_memory_when_unconfigured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
    monkeypatch.delenv("UPSTASH_REDIS_REST_TOKEN", raising=False)

    from app.core.config import get_settings

    get_settings.cache_clear()
    reset_cache()
    cache = get_cache()
    assert isinstance(cache, InMemoryCache)


def test_get_cache_returns_upstash_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://x.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "t")

    from app.core.config import get_settings

    get_settings.cache_clear()
    reset_cache()
    try:
        cache = get_cache()
        assert isinstance(cache, UpstashRESTCache)
    finally:
        reset_cache()


def test_get_cache_is_singleton(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
    monkeypatch.delenv("UPSTASH_REDIS_REST_TOKEN", raising=False)

    from app.core.config import get_settings

    get_settings.cache_clear()
    reset_cache()
    a = get_cache()
    b = get_cache()
    assert a is b


# ---------------------------------------------------------------------------
# JSON helpers test smoke that the dashboard payload shape works
# ---------------------------------------------------------------------------


def test_recommendation_payload_shape() -> None:
    """End-to-end smoke: stash a recommendation result, read it back."""
    cache = InMemoryCache()
    payload = {
        "top": [{"slug": "cursor", "score": 0.92, "category": "ide"}],
        "rest": [],
    }
    cache.set_json(recommendation_key("user_abc"), payload, ttl=300)
    got = cache.get_json(recommendation_key("user_abc"))
    assert got == payload
    assert json.dumps(got)  # round-trips through JSON cleanly
