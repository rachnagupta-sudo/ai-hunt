"""Rate limiting backed by Redis.

A small composable helper rather than a global FastAPI middleware: the
two known consumers (the assistant route and the auth-throttle on login)
need different scopes and identifiers, and a global middleware would
have to grow conditionals to pick between them. Routes call
`enforce_rate_limit(...)` (or use the `RateLimit` Depends factory) and
get a 429 raise on overrun.

## Algorithm

Fixed window counter, one key per (scope, ident, window-start).

  key = rl:v1:{scope}:{ident}:{window_bucket}

`window_bucket = int(now / window_seconds)` so the key rolls over on the
boundary. INCR + EXPIRE on first hit. Cheap, two-call, atomic enough for
the use case (LLM cost-cap, brute-force throttle).

Sliding-window or token-bucket are tighter but require Lua / scripting
on Upstash. Fixed window is fine here: at the boundary a user can fire
at most 2× the limit in 1 second, which is well under the cost-cap
(NFR-14) anyway.

## Failure mode

If Redis is down the cache wrapper returns `0` from `incrby`. We treat
that as "no rate-limit signal" and fail OPEN — the user keeps getting
service. The cost-cap circuit breaker (NFR-14, separate task) is the
hard ceiling that protects the LLM bill; the rate limiter is a comfort
layer on top, not the safety net. Fail-open here is the right tradeoff.

The middleware ALSO swallows transient Redis errors (the `Cache` ABC
already does that). We log a warning so observability picks it up.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.core.cache import Cache, get_cache
from app.core.logging import get_logger

log = get_logger("app.rate_limit")


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    """Outcome of one limit check.

    `count` is the bucket counter AFTER this hit. `remaining` clamps at 0.
    `retry_after_seconds` is what to put in the 429 Retry-After header
    when allowed=False.
    """

    allowed: bool
    count: int
    limit: int
    remaining: int
    retry_after_seconds: int
    bucket_key: str


def _bucket_key(scope: str, ident: str, window_seconds: int, *, now: float) -> tuple[str, int]:
    """Return (cache key, seconds-until-rollover)."""
    bucket = int(now // window_seconds)
    key = f"rl:v1:{scope}:{ident}:{bucket}"
    elapsed = int(now) - (bucket * window_seconds)
    retry_after = max(1, window_seconds - elapsed)
    return key, retry_after


def check_rate_limit(
    cache: Cache,
    *,
    scope: str,
    ident: str,
    limit: int,
    window_seconds: int,
    now: float | None = None,
) -> RateLimitResult:
    """Consume one token from the (scope, ident, window) bucket.

    Returns a RateLimitResult. Caller decides whether to raise 429 — see
    `enforce_rate_limit` for the standard FastAPI raise.
    """
    if limit <= 0:
        # Misconfiguration: a zero/negative limit would block everything.
        # Treat as "limit disabled" (fail-open) and log loudly.
        log.warning("rate_limit.disabled", scope=scope, limit=limit)
        return RateLimitResult(
            allowed=True,
            count=0,
            limit=limit,
            remaining=0,
            retry_after_seconds=0,
            bucket_key="",
        )

    t = now if now is not None else time.time()
    key, retry_after = _bucket_key(scope, ident, window_seconds, now=t)

    count = cache.incrby(key, 1)
    # First hit in this window — set the TTL so the bucket auto-expires.
    if count == 1:
        cache.expire(key, ttl=window_seconds + 1)

    # Cache failure / Redis blip: incrby returns 0. Fail open. Log so
    # observability catches the degraded state.
    if count == 0:
        log.warning(
            "rate_limit.cache_unavailable",
            scope=scope,
            ident=ident,
        )
        return RateLimitResult(
            allowed=True,
            count=0,
            limit=limit,
            remaining=limit,
            retry_after_seconds=0,
            bucket_key=key,
        )

    allowed = count <= limit
    remaining = max(0, limit - count)
    return RateLimitResult(
        allowed=allowed,
        count=count,
        limit=limit,
        remaining=remaining,
        retry_after_seconds=retry_after if not allowed else 0,
        bucket_key=key,
    )


def enforce_rate_limit(
    cache: Cache,
    *,
    scope: str,
    ident: str,
    limit: int,
    window_seconds: int,
    now: float | None = None,
) -> RateLimitResult:
    """Same as check_rate_limit, but raises 429 with a Retry-After header
    when the bucket is exhausted.

    The 429 detail is a stable string ('rate_limit_exceeded') so the FE
    can branch on it deterministically.
    """
    result = check_rate_limit(
        cache,
        scope=scope,
        ident=ident,
        limit=limit,
        window_seconds=window_seconds,
        now=now,
    )
    if not result.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="rate_limit_exceeded",
            headers={"Retry-After": str(result.retry_after_seconds)},
        )
    return result


# ---------------------------------------------------------------------------
# FastAPI dependency factories
# ---------------------------------------------------------------------------


def client_ip(request: Request) -> str:
    """Best-effort client IP.

    Behind Vercel / Render the real client IP arrives in the
    `x-forwarded-for` chain, NOT request.client. We trust the leftmost
    entry which both vendors document as the original client.

    Falls back to request.client.host if the header isn't present
    (direct local dev access).
    """
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        # x-forwarded-for is comma-separated: client, proxy1, proxy2
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def per_user_hourly(scope: str, limit: int) -> object:
    """FastAPI Depends factory — per-authenticated-user, 1-hour window.

    Usage in a route:
        @router.post("/api/assistant")
        def post(_=Depends(per_user_hourly("assistant", 60))):
            ...

    The dep reads the JWT-verified user via CurrentUserDep, so it MUST
    be composed AFTER the auth dep in the route signature.
    """
    from app.core.auth import current_user

    async def _dep(
        user: Annotated[object, Depends(current_user)],
        cache: Annotated[Cache, Depends(get_cache)],
    ) -> RateLimitResult:
        # `user` is a CurrentUser dataclass; user_id is a str.
        user_id = getattr(user, "user_id", None)
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="rate_limit_no_user",
            )
        return enforce_rate_limit(
            cache,
            scope=scope,
            ident=user_id,
            limit=limit,
            window_seconds=3600,
        )

    return _dep


def per_ip_per_minute(scope: str, limit: int) -> object:
    """FastAPI Depends factory — per-client-IP, 1-minute window.

    Usage:
        @router.post("/login", dependencies=[Depends(per_ip_per_minute("auth", 5))])
        def login(...): ...

    No auth required (suitable for /login throttling — NFR-15).
    """

    async def _dep(
        request: Request,
        cache: Annotated[Cache, Depends(get_cache)],
    ) -> RateLimitResult:
        return enforce_rate_limit(
            cache,
            scope=scope,
            ident=client_ip(request),
            limit=limit,
            window_seconds=60,
        )

    return _dep


__all__ = [
    "RateLimitResult",
    "check_rate_limit",
    "client_ip",
    "enforce_rate_limit",
    "per_ip_per_minute",
    "per_user_hourly",
]
