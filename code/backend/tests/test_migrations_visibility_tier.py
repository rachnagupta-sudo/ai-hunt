"""Verify the visibility_tier migration adds the column with the right default
and is reversible.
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


def test_visibility_tier_added_with_default(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)

    cols = {c["name"]: c for c in insp.get_columns("tools")}
    assert "visibility_tier" in cols
    assert cols["visibility_tier"]["nullable"] is False

    indexes = {ix["name"] for ix in insp.get_indexes("tools")}
    assert "ix_tools_visibility_tier" in indexes


def test_default_value_is_standard(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.tool import Tool

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    with Session(engine) as session:
        # Insert without visibility_tier — server default should fill it.
        session.add(
            Tool(
                slug="t",
                name="T",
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
        session.commit()

        row = session.get(Tool, "t")
        assert row is not None
        assert row.visibility_tier == "standard"


def test_can_set_overhyped_tier(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.tool import Tool

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    with Session(engine) as session:
        session.add(
            Tool(
                slug="hyped",
                name="Hyped",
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
                visibility_tier="overhyped",
            )
        )
        session.commit()

        row = session.get(Tool, "hyped")
        assert row is not None
        assert row.visibility_tier == "overhyped"


def test_downgrade_drops_column(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "20260613_0004")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)
    cols = {c["name"] for c in insp.get_columns("tools")}
    assert "visibility_tier" not in cols
