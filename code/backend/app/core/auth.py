"""Clerk JWT verification.

The frontend authenticates with Clerk's hosted widget; Clerk issues a session
JWT that the Next.js BFF forwards to us as `Authorization: Bearer <jwt>`.

We verify those JWTs against Clerk's published JWKS and expose the verified
claims via the FastAPI `current_user` dependency.

JWKS are cached in-memory for `settings.clerk_jwks_cache_seconds` (default 1h)
to avoid hammering Clerk on every request. Cache busts automatically on a
`kid` miss — i.e. when Clerk rotates a signing key, the next request that
mentions an unknown `kid` triggers a single refetch.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Annotated, Any

import httpx
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKSet
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db import get_db

log = get_logger("app.auth")

# `auto_error=False` — we surface a uniform 401 ourselves so callers see a
# consistent error envelope whether the header is missing, malformed, or
# the token fails verification.
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class CurrentUser:
    """Claims extracted from a verified Clerk session JWT."""

    user_id: str
    email: str | None
    claims: dict[str, Any]


class _JWKSCache:
    """Tiny in-process JWKS cache with TTL + on-miss refresh."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._keys: dict[str, Any] = {}
        self._fetched_at: float = 0.0
        self._url: str = ""

    def get_key(self, *, url: str, kid: str, ttl_seconds: int) -> Any:
        now = time.monotonic()
        with self._lock:
            stale = self._url != url or not self._keys or (now - self._fetched_at) > ttl_seconds
        if stale or kid not in self._keys:
            self._refresh(url)

        with self._lock:
            key = self._keys.get(kid)
        if key is None:
            raise _AuthError("Signing key not found in JWKS", status_code=401)
        return key

    def _refresh(self, url: str) -> None:
        log.info("auth.jwks.fetch", url=url)
        try:
            resp = httpx.get(url, timeout=5.0)
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPError as exc:  # network / 5xx
            log.warning("auth.jwks.fetch_failed", error=str(exc))
            raise _AuthError(
                "Unable to fetch signing keys",
                status_code=503,
            ) from exc

        jwks = PyJWKSet.from_dict(data)
        keys: dict[str, Any] = {}
        for jwk in jwks.keys:
            kid = jwk.key_id
            if not kid:
                continue
            keys[kid] = jwk.key

        with self._lock:
            self._keys = keys
            self._fetched_at = time.monotonic()
            self._url = url

    # Test seam — let tests inject keys without an HTTP server.
    def _seed(self, url: str, keys: dict[str, Any]) -> None:
        with self._lock:
            self._keys = dict(keys)
            self._fetched_at = time.monotonic()
            self._url = url


_jwks_cache = _JWKSCache()


class _AuthError(Exception):
    def __init__(self, message: str, *, status_code: int = 401) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _verify_token(token: str, settings: Settings) -> dict[str, Any]:
    if not settings.clerk_jwks_url or not settings.clerk_issuer:
        # Refuse to silently accept tokens just because env is unconfigured.
        raise _AuthError(
            "Auth is not configured (CLERK_JWKS_URL/CLERK_ISSUER unset)",
            status_code=503,
        )

    try:
        header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as exc:
        raise _AuthError(f"Malformed token: {exc}") from exc

    kid = header.get("kid")
    if not kid:
        raise _AuthError("Token missing 'kid' header")

    key = _jwks_cache.get_key(
        url=settings.clerk_jwks_url,
        kid=kid,
        ttl_seconds=settings.clerk_jwks_cache_seconds,
    )

    decode_kwargs: dict[str, Any] = {
        "algorithms": ["RS256"],
        "issuer": settings.clerk_issuer,
        "options": {"require": ["exp", "iat", "iss", "sub"]},
    }
    if settings.clerk_audience:
        decode_kwargs["audience"] = settings.clerk_audience

    try:
        claims: dict[str, Any] = jwt.decode(token, key=key, **decode_kwargs)
    except jwt.ExpiredSignatureError as exc:
        raise _AuthError("Token expired") from exc
    except jwt.InvalidIssuerError as exc:
        raise _AuthError("Invalid issuer") from exc
    except jwt.InvalidTokenError as exc:
        raise _AuthError(f"Invalid token: {exc}") from exc

    return claims


async def current_user(
    request: Request,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    """FastAPI dependency: returns the verified Clerk session for this request.

    Raises 401 on missing/invalid token; 503 if auth is unconfigured or JWKS
    can't be fetched (so we never silently treat unauthenticated requests as
    authenticated when Clerk is down).
    """
    if creds is None or creds.scheme.lower() != "bearer" or not creds.credentials:
        raise _unauthorized("Missing or malformed Authorization header")

    try:
        claims = _verify_token(creds.credentials, settings)
    except _AuthError as exc:
        if exc.status_code == 503:
            raise HTTPException(status_code=503, detail=exc.message) from exc
        raise _unauthorized(exc.message) from exc

    user_id = claims.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise _unauthorized("Token missing 'sub'")

    email = claims.get("email")
    if email is not None and not isinstance(email, str):
        email = None

    request.state.user_id = user_id
    return CurrentUser(user_id=user_id, email=email, claims=claims)


CurrentUserDep = Annotated[CurrentUser, Depends(current_user)]


async def ensured_current_user(
    user: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> CurrentUser:
    """Like `current_user`, but also lazy-materializes the row in `users`.

    Use this on endpoints that immediately do `user_id`-scoped DB writes
    (profile create, bookmarks, reviews, …). It guards against the race
    where a brand-new Clerk user hits the API before the `user.created`
    webhook has fired — without it, those first writes would FK-fail.

    A 401 from `current_user` propagates through unchanged.
    """
    # Local import — app.repos.users imports app.models.user → app.db, which
    # is fine, but keep it local to make the dependency direction explicit.
    from app.repos.users import ensure_user

    if user.email is None:
        # Token didn't carry an email. Skip the materialize; webhook is the
        # only path that will populate the row. The endpoint can still 401
        # if it requires the row.
        return user

    ensure_user(db, user_id=user.user_id, email=user.email)
    db.commit()
    return user


EnsuredCurrentUserDep = Annotated[CurrentUser, Depends(ensured_current_user)]

__all__ = [
    "CurrentUser",
    "CurrentUserDep",
    "EnsuredCurrentUserDep",
    "current_user",
    "ensured_current_user",
]
