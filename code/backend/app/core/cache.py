"""Per-user JSON cache backed by Upstash Redis (REST).

Used by the recommender (E03-Th02-S01) to hold a 5-minute personalised
ranking per user (D-8); also reusable for the assistant rate-limit and
$-cap counters in E06.

## Backends

The `Cache` interface has two implementations:

  * `UpstashRESTCache` — talks to Upstash via HTTPS (`/get`, `/set`,
    `/del`, plus `/incrby`/`/expire` for counters). Production wiring.
  * `InMemoryCache` — single-process dict with TTL. Used when
    `upstash_redis_rest_url` is empty (dev / tests / CI without secrets)
    so the rest of the stack still works.

Backend choice happens once at module load via `get_cache()`. Both
implementations are sync (Upstash REST is "one HTTP call per command", so
we don't gain much from async) which keeps call sites simple.

## Keys

Keys are namespaced. Helpers compose them so callers don't sprinkle
strings:

  * `recommendation_key(user_id)`   → `rec:v1:{user_id}`
  * `rate_limit_key(scope, ident)`  → `rl:v1:{scope}:{ident}`
  * `cost_cap_key(scope)`           → `cost:v1:{scope}`

The `v1` segment is a deliberate cache-bust handle: bump it when the
recommender output shape changes incompatibly so old keys are ignored
without a flush.

## JSON

`get_json` / `set_json` round-trip arbitrary JSON-serialisable values.
TTLs are seconds; pass `ttl=None` for persistent keys (don't do that for
recommendations — they MUST expire per D-8).
"""

from __future__ import annotations

import json
import threading
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

log = get_logger("app.cache")


class Cache(ABC):
    """Minimal interface every backend implements. Sync.

    Methods:
      - get(key) -> str | None
      - set(key, value, *, ttl) -> None     # ttl in seconds; None = persist
      - delete(key) -> int                   # number of keys deleted (0 or 1)
      - incrby(key, n=1) -> int              # atomic counter; creates key if absent
      - expire(key, ttl) -> bool             # set TTL on existing key
    """

    @abstractmethod
    def get(self, key: str) -> str | None: ...

    @abstractmethod
    def set(self, key: str, value: str, *, ttl: int | None = None) -> None: ...

    @abstractmethod
    def delete(self, key: str) -> int: ...

    @abstractmethod
    def incrby(self, key: str, n: int = 1) -> int: ...

    @abstractmethod
    def expire(self, key: str, ttl: int) -> bool: ...

    # --- JSON helpers (concrete; rely on get/set) -----------------------

    def get_json(self, key: str) -> Any:
        raw = self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            log.warning("cache.json_decode_failed", key=key)
            return None

    def set_json(self, key: str, value: Any, *, ttl: int | None) -> None:
        self.set(key, json.dumps(value, separators=(",", ":")), ttl=ttl)


class InMemoryCache(Cache):
    """Single-process TTL cache. Thread-safe. For dev / tests only.

    Lazy expiration: entries are dropped on the next access past their TTL.
    A background sweep would be wasted work at our scale.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # value, expires_at (None = persist)
        self._data: dict[str, tuple[str, float | None]] = {}

    def _now(self) -> float:
        return time.monotonic()

    def _expired(self, expires_at: float | None) -> bool:
        return expires_at is not None and self._now() > expires_at

    def get(self, key: str) -> str | None:
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if self._expired(expires_at):
                self._data.pop(key, None)
                return None
            return value

    def set(self, key: str, value: str, *, ttl: int | None = None) -> None:
        expires_at = self._now() + ttl if ttl is not None else None
        with self._lock:
            self._data[key] = (value, expires_at)

    def delete(self, key: str) -> int:
        with self._lock:
            return 1 if self._data.pop(key, None) is not None else 0

    def incrby(self, key: str, n: int = 1) -> int:
        with self._lock:
            entry = self._data.get(key)
            current = 0
            expires_at: float | None = None
            if entry is not None:
                value, expires_at = entry
                if self._expired(expires_at):
                    current = 0
                    expires_at = None
                else:
                    try:
                        current = int(value)
                    except ValueError as exc:
                        raise ValueError(
                            f"incrby: existing value at {key!r} is not an integer",
                        ) from exc
            new = current + n
            self._data[key] = (str(new), expires_at)
            return new

    def expire(self, key: str, ttl: int) -> bool:
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return False
            value, expires_at = entry
            if self._expired(expires_at):
                self._data.pop(key, None)
                return False
            self._data[key] = (value, self._now() + ttl)
            return True

    def clear(self) -> None:
        """Test-only — flush everything."""
        with self._lock:
            self._data.clear()


class UpstashRESTCache(Cache):
    """Production cache talking to Upstash Redis over HTTPS.

    Each call is one HTTP request. Upstash REST returns
    `{"result": <value>}` on success and `{"error": "..."}` on failure.
    We surface failures as warnings + a sensible default (None / 0 /
    False) rather than raising, so a Redis blip never takes the dashboard
    down.
    """

    def __init__(
        self,
        *,
        url: str,
        token: str,
        client: httpx.Client | None = None,
    ) -> None:
        self._url = url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"}
        self._client = client or httpx.Client(timeout=2.5)

    def _call(self, *parts: str | int) -> Any:
        path = "/" + "/".join(_quote(str(p)) for p in parts)
        try:
            resp = self._client.get(self._url + path, headers=self._headers)
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPError as exc:
            log.warning("cache.upstash.http_error", path=path, error=str(exc))
            return None
        if "error" in data:
            log.warning("cache.upstash.error", path=path, error=data["error"])
            return None
        return data.get("result")

    def get(self, key: str) -> str | None:
        result = self._call("get", key)
        if result is None:
            return None
        return str(result)

    def set(self, key: str, value: str, *, ttl: int | None = None) -> None:
        if ttl is None:
            self._call("set", key, value)
        else:
            self._call("set", key, value, "EX", ttl)

    def delete(self, key: str) -> int:
        result = self._call("del", key)
        try:
            return int(result) if result is not None else 0
        except (TypeError, ValueError):
            return 0

    def incrby(self, key: str, n: int = 1) -> int:
        result = self._call("incrby", key, n)
        try:
            return int(result) if result is not None else 0
        except (TypeError, ValueError):
            return 0

    def expire(self, key: str, ttl: int) -> bool:
        result = self._call("expire", key, ttl)
        try:
            return int(result) == 1
        except (TypeError, ValueError):
            return False


def _quote(s: str) -> str:
    """URL-quote a single Upstash REST path segment.

    Upstash treats path segments as raw values, so colons, slashes, and
    spaces in keys must be encoded.
    """
    from urllib.parse import quote

    return quote(s, safe="")


# ---------------------------------------------------------------------------
# Module-level wiring
# ---------------------------------------------------------------------------

_cache_lock = threading.Lock()
_cache_instance: Cache | None = None


def get_cache(settings: Settings | None = None) -> Cache:
    """Return the process-wide cache. Builds on first call.

    Choice of backend is one-shot: the first caller wins. Tests that need
    to swap backends should call `reset_cache()` first.
    """
    global _cache_instance
    settings = settings or get_settings()
    with _cache_lock:
        if _cache_instance is not None:
            return _cache_instance
        if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
            _cache_instance = UpstashRESTCache(
                url=settings.upstash_redis_rest_url,
                token=settings.upstash_redis_rest_token,
            )
            log.info("cache.backend", backend="upstash")
        else:
            _cache_instance = InMemoryCache()
            log.info("cache.backend", backend="in_memory")
        return _cache_instance


def reset_cache() -> None:
    """Test seam — drop the cached instance so the next `get_cache()` rebuilds."""
    global _cache_instance
    with _cache_lock:
        _cache_instance = None


# ---------------------------------------------------------------------------
# Key helpers
# ---------------------------------------------------------------------------

KEY_VERSION = "v1"


def recommendation_key(user_id: str) -> str:
    """Per-user recommendation cache key. Bump KEY_VERSION on incompatible
    output-shape changes."""
    return f"rec:{KEY_VERSION}:{user_id}"


def rate_limit_key(scope: str, ident: str) -> str:
    """Counter key for E06 rate-limiting (`per-user/hour`, `per-IP/min`)."""
    return f"rl:{KEY_VERSION}:{scope}:{ident}"


def cost_cap_key(scope: str) -> str:
    """Counter key for the LLM $-cap circuit breaker (NFR-14)."""
    return f"cost:{KEY_VERSION}:{scope}"


def recommendation_key_for_limit(user_id: str, limit: int) -> str:
    """The actual key the recommendations route uses — namespaced by limit
    because /api/recommendations?limit=6 and ?limit=12 are different
    payloads (D-8). The plain `recommendation_key()` above is the prefix.

    Kept here (not in the route module) so callers wanting to bust the
    cache don't import from a router.
    """
    return f"{recommendation_key(user_id)}:limit={limit}"


def invalidate_user_recommendations(
    cache: Cache,
    user_id: str,
    *,
    max_limit: int = 24,
) -> int:
    """Drop every per-user recommendation cache entry for `user_id`.

    The recommendations cache is keyed by (user_id, limit), where `limit`
    is bounded to 1..MAX_LIMIT (24). Profile edits and account events MUST
    invalidate ALL of them so a re-rank fires on the next read regardless
    of which `?limit=` the FE asked for (BR-10).

    There's no SCAN/DEL-by-pattern in the wrapper (Upstash REST exposes
    SCAN but it's awkward over HTTP). Delete-by-id over the small bounded
    range is fine: max ~24 cache writes per profile edit, which happens
    rarely. Returns the count of keys actually deleted.
    """
    if max_limit < 1:
        return 0
    deleted = 0
    for limit in range(1, max_limit + 1):
        deleted += cache.delete(recommendation_key_for_limit(user_id, limit))
    return deleted


__all__ = [
    "Cache",
    "InMemoryCache",
    "UpstashRESTCache",
    "cost_cap_key",
    "get_cache",
    "invalidate_user_recommendations",
    "rate_limit_key",
    "recommendation_key",
    "recommendation_key_for_limit",
    "reset_cache",
]
