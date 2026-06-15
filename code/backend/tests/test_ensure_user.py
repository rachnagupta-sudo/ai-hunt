"""Direct tests for the ensure_user repo helper.

The webhook tests already cover the integration path; this file exercises the
helper's branches in isolation: insert, no-op when unchanged, email update,
restore-after-delete, race recovery.
"""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models.user import User
from app.repos.users import ensure_user


@pytest.fixture()
def session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


def test_inserts_when_missing(session: Session) -> None:
    u = ensure_user(session, user_id="user_1", email="a@example.com")
    session.commit()
    assert u.user_id == "user_1"
    assert u.email == "a@example.com"
    assert u.deleted_at is None
    assert session.get(User, "user_1") is u


def test_is_idempotent_when_unchanged(session: Session) -> None:
    a = ensure_user(session, user_id="user_1", email="a@example.com")
    session.commit()
    b = ensure_user(session, user_id="user_1", email="a@example.com")
    session.commit()
    assert a is b
    count = session.scalar(select(func.count()).select_from(User))
    assert count == 1


def test_updates_email_on_change(session: Session) -> None:
    ensure_user(session, user_id="user_1", email="old@example.com")
    session.commit()
    u = ensure_user(session, user_id="user_1", email="new@example.com")
    session.commit()
    assert u.email == "new@example.com"


def test_clears_deleted_at_on_re_create(session: Session) -> None:
    u = ensure_user(session, user_id="user_1", email="a@example.com")
    u.deleted_at = datetime.now(UTC)
    session.commit()

    restored = ensure_user(session, user_id="user_1", email="a@example.com")
    session.commit()
    assert restored.deleted_at is None


def test_recovers_from_concurrent_insert(session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    """Simulate a race: between our `session.get(...) is None` check and our
    INSERT, another transaction commits the same row. Our flush hits an
    IntegrityError; ensure_user must roll back the savepoint and surface the
    winning row instead of bubbling the error.
    """
    # Pre-create the row "from another transaction" by inserting + committing
    # *before* we patch session.get to lie.
    session.add(User(user_id="user_1", email="winner@example.com"))
    session.commit()

    # Make ensure_user think the row is missing so it tries the INSERT path.
    real_get = session.get

    def fake_get(model: object, key: object) -> object:
        # Lie only on the first call (the existence-check inside ensure_user).
        # The recovery branch's session.get() must return the real row.
        if not getattr(fake_get, "lied", False):
            fake_get.lied = True  # type: ignore[attr-defined]
            return None
        return real_get(model, key)

    monkeypatch.setattr(session, "get", fake_get)

    u = ensure_user(session, user_id="user_1", email="loser@example.com")
    session.commit()

    # Email from the racing caller wins (Clerk is the source of truth and
    # ensure_user always reflects the caller's email forward).
    assert u.email == "loser@example.com"
    # Still exactly one row.
    rows = session.query(User).all()
    assert len(rows) == 1
