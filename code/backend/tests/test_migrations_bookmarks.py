"""Verify the bookmarks-table migration runs end-to-end and the schema
matches the SQLAlchemy model.

Cascade tests use an in-memory SQLite engine with PRAGMA foreign_keys=ON
so we exercise the ON DELETE CASCADE legs that prod Postgres enforces.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture()
def alembic_cfg(tmp_path: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Config:
    db_path = tmp_path / "test.db"  # type: ignore[attr-defined]
    url = f"sqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", url)

    from app.core.config import get_settings

    get_settings.cache_clear()

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def _engine(alembic_cfg: Config):  # type: ignore[no-untyped-def]
    """Open the test engine + enable SQLite FK enforcement."""
    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn: object, _: object) -> None:  # pragma: no cover
        try:
            cur = dbapi_conn.cursor()  # type: ignore[attr-defined]
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
        except Exception:
            pass

    return engine


def test_bookmarks_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = _engine(alembic_cfg)
    insp = inspect(engine)

    assert "bookmarks" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("bookmarks")}
    assert set(cols) == {"user_id", "tool_slug", "created_at"}
    assert cols["user_id"]["nullable"] is False
    assert cols["tool_slug"]["nullable"] is False
    assert cols["created_at"]["nullable"] is False

    pk = insp.get_pk_constraint("bookmarks")
    assert set(pk["constrained_columns"]) == {"user_id", "tool_slug"}

    fks = insp.get_foreign_keys("bookmarks")
    by_col = {tuple(f["constrained_columns"]): f for f in fks}
    assert by_col[("user_id",)]["referred_table"] == "users"
    assert by_col[("tool_slug",)]["referred_table"] == "tools"

    indexes = {ix["name"] for ix in insp.get_indexes("bookmarks")}
    assert "ix_bookmarks_user_created" in indexes
    assert "ix_bookmarks_tool_slug" in indexes


def test_downgrade_drops_table(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "20260613_0005")

    engine = _engine(alembic_cfg)
    insp = inspect(engine)
    assert "bookmarks" not in insp.get_table_names()
    assert "users" in insp.get_table_names()
    assert "tools" in insp.get_table_names()


def _add_user_and_tool(session, *, user_id: str, slug: str) -> None:  # type: ignore[no-untyped-def]
    from app.models.tool import Tool
    from app.models.user import User

    session.add(User(user_id=user_id, email=f"{user_id}@example.com"))
    session.flush()
    session.add(
        Tool(
            slug=slug,
            name=slug,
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


def test_bookmark_round_trip(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.bookmark import Bookmark

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _add_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Bookmark(user_id="u1", tool_slug="cursor"))
        session.commit()

        row = session.get(Bookmark, ("u1", "cursor"))
        assert row is not None
        assert row.created_at is not None


def test_cascade_on_user_delete(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.bookmark import Bookmark
    from app.models.user import User

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _add_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Bookmark(user_id="u1", tool_slug="cursor"))
        session.commit()

        u = session.get(User, "u1")
        assert u is not None
        session.delete(u)
        session.commit()

        assert session.get(Bookmark, ("u1", "cursor")) is None


def test_cascade_on_tool_delete(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.bookmark import Bookmark
    from app.models.tool import Tool

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _add_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Bookmark(user_id="u1", tool_slug="cursor"))
        session.commit()

        t = session.get(Tool, "cursor")
        assert t is not None
        session.delete(t)
        session.commit()

        assert session.get(Bookmark, ("u1", "cursor")) is None


def test_composite_pk_prevents_duplicates(alembic_cfg: Config) -> None:
    """A user can't bookmark the same tool twice — the composite PK enforces
    uniqueness."""
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    from app.models.bookmark import Bookmark

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _add_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Bookmark(user_id="u1", tool_slug="cursor"))
        session.commit()

        session.add(Bookmark(user_id="u1", tool_slug="cursor"))
        with pytest.raises(IntegrityError):
            session.commit()
