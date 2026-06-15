"""Verify the users-table migration runs end-to-end and the schema matches
the SQLAlchemy model.

We run Alembic against an in-memory SQLite DB to keep the test hermetic. The
schema is portable enough for SQLite to apply (the partial index on
deleted_at is Postgres-only, but Alembic emits it via op.create_index with a
postgresql_where dialect kwarg, which SQLite ignores).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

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


def test_users_migration_upgrade_creates_expected_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)

    assert "users" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("users")}
    assert set(cols) == {"user_id", "email", "created_at", "deleted_at"}
    assert cols["user_id"]["nullable"] is False
    assert cols["email"]["nullable"] is False
    assert cols["created_at"]["nullable"] is False
    assert cols["deleted_at"]["nullable"] is True

    pk = insp.get_pk_constraint("users")
    assert pk["constrained_columns"] == ["user_id"]

    uniques = insp.get_unique_constraints("users")
    assert any(u["column_names"] == ["email"] for u in uniques)


def test_users_migration_downgrade_drops_table(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)
    assert "users" not in insp.get_table_names()


def test_user_model_can_round_trip(alembic_cfg: Config) -> None:
    """Insert + read using the SQLAlchemy model — proves model and migration agree."""
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.user import User

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    with Session(engine) as session:
        session.add(User(user_id="user_test_123", email="alice@example.com"))
        session.commit()

        row = session.get(User, "user_test_123")
        assert row is not None
        assert row.email == "alice@example.com"
        assert row.deleted_at is None
        assert row.created_at is not None
