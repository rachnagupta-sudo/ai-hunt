"""Verify the reviews-table migration matches the SQLAlchemy model and
exercises the cascade legs.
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


def _seed_user_and_tool(session, *, user_id: str, slug: str) -> None:  # type: ignore[no-untyped-def]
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


def test_reviews_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    insp = inspect(_engine(alembic_cfg))
    assert "reviews" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("reviews")}
    assert set(cols) == {
        "id",
        "user_id",
        "tool_slug",
        "stars",
        "text",
        "productivity_gain_hours",
        "created_at",
        "hidden",
    }
    assert cols["productivity_gain_hours"]["nullable"] is True
    assert cols["hidden"]["nullable"] is False

    pk = insp.get_pk_constraint("reviews")
    assert pk["constrained_columns"] == ["id"]

    fks = {tuple(f["constrained_columns"]): f for f in insp.get_foreign_keys("reviews")}
    assert fks[("user_id",)]["referred_table"] == "users"
    assert fks[("tool_slug",)]["referred_table"] == "tools"

    indexes = {ix["name"] for ix in insp.get_indexes("reviews")}
    assert "ix_reviews_tool_created" in indexes
    assert "ix_reviews_user_id" in indexes


def test_downgrade_drops_table(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "20260613_0006")

    insp = inspect(_engine(alembic_cfg))
    assert "reviews" not in insp.get_table_names()
    assert "users" in insp.get_table_names()
    assert "tools" in insp.get_table_names()


def test_review_round_trip(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.review import Review

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(
            Review(
                user_id="u1",
                tool_slug="cursor",
                stars=5,
                text="Saved my whole afternoon.",
                productivity_gain_hours=4,
            )
        )
        session.commit()

        rows = session.query(Review).all()
        assert len(rows) == 1
        row = rows[0]
        assert row.id is not None
        assert row.stars == 5
        assert row.productivity_gain_hours == 4
        assert row.hidden is False  # default
        assert row.created_at is not None


def test_review_default_hidden_false(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.review import Review

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Review(user_id="u1", tool_slug="cursor", stars=3, text="Decent."))
        session.commit()
        row = session.query(Review).one()
        assert row.hidden is False


def test_stars_check_constraint_rejects_zero(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    from app.models.review import Review

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Review(user_id="u1", tool_slug="cursor", stars=0, text="Zero stars."))
        with pytest.raises(IntegrityError):
            session.commit()


def test_stars_check_constraint_rejects_six(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    from app.models.review import Review

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Review(user_id="u1", tool_slug="cursor", stars=6, text="Too many."))
        with pytest.raises(IntegrityError):
            session.commit()


def test_productivity_gain_hours_nonneg(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    from app.models.review import Review

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(
            Review(
                user_id="u1",
                tool_slug="cursor",
                stars=3,
                text="OK",
                productivity_gain_hours=-1,
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()


def test_cascade_on_user_delete(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.review import Review
    from app.models.user import User

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Review(user_id="u1", tool_slug="cursor", stars=4, text="Solid."))
        session.commit()

        u = session.get(User, "u1")
        assert u is not None
        session.delete(u)
        session.commit()

        assert session.query(Review).count() == 0


def test_cascade_on_tool_delete(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.review import Review
    from app.models.tool import Tool

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        _seed_user_and_tool(session, user_id="u1", slug="cursor")
        session.flush()
        session.add(Review(user_id="u1", tool_slug="cursor", stars=4, text="Solid."))
        session.commit()

        t = session.get(Tool, "cursor")
        assert t is not None
        session.delete(t)
        session.commit()

        assert session.query(Review).count() == 0
