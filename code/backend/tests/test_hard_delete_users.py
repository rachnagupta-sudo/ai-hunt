"""Tests for the daily GDPR hard-delete job."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.db import Base
from app.jobs.hard_delete_users import hard_delete_users
from app.models.audit import AuditLog
from app.models.profile import Profile
from app.models.user import User


@pytest.fixture()
def session_factory() -> Generator[sessionmaker[Session], None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Enable FK enforcement so the profile cascade actually fires under SQLite.
    from sqlalchemy import event

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn: object, _: object) -> None:  # pragma: no cover
        try:
            cur = dbapi_conn.cursor()  # type: ignore[attr-defined]
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
        except Exception:
            pass

    Base.metadata.create_all(engine)
    SL = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    yield SL
    engine.dispose()


def _settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "env": "test",
        "log_level": "INFO",
        # disabled by default — no real Clerk calls in tests
        "clerk_secret_key": "",
        "gdpr_hard_delete_after_days": 30,
    }
    base.update(overrides)
    return Settings(**base)


def _seed_user(
    sf: sessionmaker[Session],
    *,
    user_id: str,
    deleted_days_ago: int | None,
    with_profile: bool = False,
) -> None:
    with sf() as s:
        u = User(user_id=user_id, email=f"{user_id}@example.com")
        if deleted_days_ago is not None:
            u.deleted_at = datetime.now(UTC) - timedelta(days=deleted_days_ago)
        s.add(u)
        s.flush()
        if with_profile:
            s.add(
                Profile(
                    user_id=user_id,
                    department="software_development",
                    role="backend",
                    tasks=["coding", "debugging"],
                    priorities=["save_time"],
                )
            )
        s.commit()


def test_deletes_only_users_past_cutoff(
    session_factory: sessionmaker[Session],
) -> None:
    sf = session_factory
    _seed_user(sf, user_id="u_old", deleted_days_ago=40)
    _seed_user(sf, user_id="u_recent", deleted_days_ago=10)
    _seed_user(sf, user_id="u_active", deleted_days_ago=None)

    with sf() as s:
        result = hard_delete_users(session=s, settings=_settings())

    assert result.candidates == 1
    assert result.deleted == 1
    assert result.skipped == 0

    with sf() as s:
        assert s.get(User, "u_old") is None
        assert s.get(User, "u_recent") is not None
        assert s.get(User, "u_active") is not None


def test_cascades_to_profile(
    session_factory: sessionmaker[Session],
) -> None:
    sf = session_factory
    _seed_user(sf, user_id="u_cascade", deleted_days_ago=40, with_profile=True)

    with sf() as s:
        hard_delete_users(session=s, settings=_settings())

    with sf() as s:
        assert s.get(User, "u_cascade") is None
        assert s.get(Profile, "u_cascade") is None


def test_writes_audit_log(
    session_factory: sessionmaker[Session],
) -> None:
    sf = session_factory
    _seed_user(sf, user_id="u_audit", deleted_days_ago=35)

    with sf() as s:
        hard_delete_users(session=s, settings=_settings())

    with sf() as s:
        events = list(s.scalars(select(AuditLog).where(AuditLog.event == "account.hard_delete")))
        assert len(events) == 1
        meta = events[0].meta
        assert meta["user_id"] == "u_audit"
        assert meta["email"] == "u_audit@example.com"
        assert meta["deleted_at"] is not None


def test_clerk_404_treated_as_success(
    session_factory: sessionmaker[Session],
) -> None:
    """If Clerk has already lost the user, we still hard-delete locally."""
    sf = session_factory
    _seed_user(sf, user_id="u_404", deleted_days_ago=40)

    handler = httpx.MockTransport(lambda req: httpx.Response(404, text="not found"))
    with httpx.Client(transport=handler) as client, sf() as s:
        hard_delete_users(
            session=s,
            settings=_settings(clerk_secret_key="sk_test_xyz"),
            http_client=client,
        )

    with sf() as s:
        assert s.get(User, "u_404") is None


def test_clerk_5xx_skips_user(
    session_factory: sessionmaker[Session],
) -> None:
    """Clerk transient failure: skip this user, leave the local row, retry
    on the next cron run. Never delete locally before Clerk acks."""
    sf = session_factory
    _seed_user(sf, user_id="u_500", deleted_days_ago=40)
    _seed_user(sf, user_id="u_ok", deleted_days_ago=40)

    state = {"calls": 0}

    def handle(req: httpx.Request) -> httpx.Response:
        state["calls"] += 1
        if "u_500" in str(req.url):
            return httpx.Response(503, text="upstream blew up")
        return httpx.Response(200, json={})

    handler = httpx.MockTransport(handle)
    with httpx.Client(transport=handler) as client, sf() as s:
        result = hard_delete_users(
            session=s,
            settings=_settings(clerk_secret_key="sk_test_xyz"),
            http_client=client,
        )

    assert result.deleted == 1
    assert result.skipped == 1

    with sf() as s:
        assert s.get(User, "u_500") is not None  # preserved for retry
        assert s.get(User, "u_ok") is None


def test_unconfigured_clerk_secret_skips_clerk_only(
    session_factory: sessionmaker[Session],
) -> None:
    """clerk_secret_key empty → we still hard-delete locally, but log a
    warning and don't call Clerk. Allows the cron to run in dev/test."""
    sf = session_factory
    _seed_user(sf, user_id="u_no_secret", deleted_days_ago=40)

    with sf() as s:
        result = hard_delete_users(session=s, settings=_settings(clerk_secret_key=""))

    assert result.deleted == 1
    with sf() as s:
        assert s.get(User, "u_no_secret") is None


def test_no_candidates_is_a_noop(
    session_factory: sessionmaker[Session],
) -> None:
    sf = session_factory
    _seed_user(sf, user_id="u_alive", deleted_days_ago=None)

    with sf() as s:
        result = hard_delete_users(session=s, settings=_settings())

    assert result.candidates == 0
    assert result.deleted == 0
    assert result.skipped == 0


def test_idempotent_across_runs(
    session_factory: sessionmaker[Session],
) -> None:
    sf = session_factory
    _seed_user(sf, user_id="u_x", deleted_days_ago=40)

    with sf() as s:
        first = hard_delete_users(session=s, settings=_settings())
        second = hard_delete_users(session=s, settings=_settings())

    assert first.deleted == 1
    assert second.deleted == 0
