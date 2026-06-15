"""Verify the profiles-table migration runs end-to-end and the schema matches
the SQLAlchemy model.

Run Alembic against an in-memory SQLite DB. The Postgres ARRAY columns fall
back to JSON via the model+migration's `.with_variant(JSON, 'sqlite')`.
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


def test_profiles_migration_creates_expected_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)

    assert "profiles" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("profiles")}
    assert set(cols) == {"user_id", "department", "role", "tasks", "priorities", "updated_at"}
    assert cols["user_id"]["nullable"] is False
    assert cols["department"]["nullable"] is False
    assert cols["role"]["nullable"] is False
    assert cols["tasks"]["nullable"] is False
    assert cols["priorities"]["nullable"] is False

    pk = insp.get_pk_constraint("profiles")
    assert pk["constrained_columns"] == ["user_id"]

    fks = insp.get_foreign_keys("profiles")
    assert any(
        fk["referred_table"] == "users"
        and fk["constrained_columns"] == ["user_id"]
        and fk["referred_columns"] == ["user_id"]
        for fk in fks
    )


def test_profiles_downgrade_drops_table(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "20260612_0001")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)
    assert "profiles" not in insp.get_table_names()
    # users still around
    assert "users" in insp.get_table_names()


def test_profile_model_round_trip(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.profile import Profile
    from app.models.user import User

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    # SQLite doesn't enforce FKs unless asked; profiles need a parent user.
    with Session(engine) as session:
        session.add(User(user_id="user_x", email="x@example.com"))
        session.commit()

        session.add(
            Profile(
                user_id="user_x",
                department="Software Development",
                role="Backend",
                tasks=["coding", "debugging", "documentation"],
                priorities=["save_time", "automation"],
            )
        )
        session.commit()

        row = session.get(Profile, "user_x")
        assert row is not None
        assert row.department == "Software Development"
        assert row.role == "Backend"
        assert row.tasks == ["coding", "debugging", "documentation"]
        assert row.priorities == ["save_time", "automation"]
        assert row.updated_at is not None


def test_profile_cascades_on_user_delete(alembic_cfg: Config) -> None:
    """Deleting the user should cascade-delete the profile (Postgres semantics
    via ON DELETE CASCADE). On SQLite we have to enable PRAGMA foreign_keys.
    """
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy import event
    from sqlalchemy.orm import Session

    from app.models.profile import Profile
    from app.models.user import User

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn: object, _: object) -> None:  # pragma: no cover
        try:
            cur = dbapi_conn.cursor()  # type: ignore[attr-defined]
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
        except Exception:
            pass

    with Session(engine) as session:
        session.add(User(user_id="user_y", email="y@example.com"))
        session.flush()
        session.add(
            Profile(
                user_id="user_y",
                department="Marketing",
                role="Content",
                tasks=["writing"],
                priorities=["save_time"],
            )
        )
        session.commit()

        # Hard-delete the user.
        user = session.get(User, "user_y")
        assert user is not None
        session.delete(user)
        session.commit()

        assert session.get(Profile, "user_y") is None
