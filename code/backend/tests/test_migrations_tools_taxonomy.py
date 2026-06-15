"""Verify the tools + taxonomy migration runs end-to-end and the schemas
match the SQLAlchemy models.

We run Alembic against an in-memory SQLite DB. The Postgres GIN indexes on
text[] columns are skipped on SQLite by the migration's dialect guard, so
the test confirms only the portable bits (table shape, btree index,
self-referential FK on taxonomy).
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


def test_tools_table_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)

    assert "tools" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("tools")}
    # Core columns from the initial migration. Additive columns (e.g.
    # visibility_tier from 20260613_0005) are tested in their own files —
    # we only assert the original set is a *subset* here so this test
    # doesn't break every time editorial adds a field.
    core_columns = {
        "slug",
        "name",
        "category",
        "description",
        "pros",
        "cons",
        "pricing",
        "free_tier",
        "roles",
        "tasks",
        "priorities",
        "score_trust",
        "score_productivity",
        "score_ease",
        "alternatives",
        "website_url",
        "updated_at",
    }
    assert core_columns.issubset(set(cols))
    assert cols["slug"]["nullable"] is False
    assert insp.get_pk_constraint("tools")["constrained_columns"] == ["slug"]

    # Btree on score_trust is portable; GIN ones are pg-only and skipped.
    indexes = {ix["name"] for ix in insp.get_indexes("tools")}
    assert "ix_tools_score_trust_desc" in indexes


def test_taxonomy_table_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)

    assert "taxonomy" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("taxonomy")}
    assert set(cols) == {"kind", "key", "label", "parent_key"}
    assert cols["kind"]["nullable"] is False
    assert cols["key"]["nullable"] is False
    assert cols["label"]["nullable"] is False
    assert cols["parent_key"]["nullable"] is True

    pk = insp.get_pk_constraint("taxonomy")
    assert set(pk["constrained_columns"]) == {"kind", "key"}

    # parent_key is intentionally NOT a foreign key after migration
    # 20260615_0009 — see that migration's docstring for the
    # composite-PK / single-column-FK mismatch that caused inserts to
    # fail with 'foreign key mismatch'. Editorial validation lives in
    # data/taxonomy.json (app.taxonomy.get_taxonomy()).
    fks = insp.get_foreign_keys("taxonomy")
    assert fks == []


def test_downgrade_drops_both_tables(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "20260612_0003")

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    insp = inspect(engine)
    assert "tools" not in insp.get_table_names()
    assert "taxonomy" not in insp.get_table_names()
    # Earlier tables remain.
    assert "users" in insp.get_table_names()
    assert "profiles" in insp.get_table_names()
    assert "audit_log" in insp.get_table_names()


def test_tool_model_round_trip(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.tool import Tool

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    with Session(engine) as session:
        session.add(
            Tool(
                slug="cursor",
                name="Cursor",
                category="ide",
                description="An AI-first IDE.",
                pros=["fast tab-complete", "good context window"],
                cons=["paid tiers required for power use"],
                pricing={"free": True, "pro_usd_month": 20},
                free_tier=True,
                roles=["frontend", "backend", "fullstack"],
                tasks=["coding", "debugging", "refactoring"],
                priorities=["faster_coding", "save_time"],
                score_trust=85,
                score_productivity=90,
                score_ease=80,
                alternatives=["copilot", "windsurf"],
                website_url="https://cursor.com",
            )
        )
        session.commit()

        row = session.get(Tool, "cursor")
        assert row is not None
        assert row.name == "Cursor"
        assert row.pros == ["fast tab-complete", "good context window"]
        assert row.pricing == {"free": True, "pro_usd_month": 20}
        assert row.free_tier is True
        assert row.roles == ["frontend", "backend", "fullstack"]
        assert row.score_trust == 85
        assert row.alternatives == ["copilot", "windsurf"]


def test_taxonomy_model_round_trip(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.orm import Session

    from app.models.taxonomy import TaxonomyTerm

    engine = create_engine(alembic_cfg.get_main_option("sqlalchemy.url"))
    with Session(engine) as session:
        session.add(
            TaxonomyTerm(
                kind="department", key="software_development", label="Software Development"
            )
        )
        session.flush()
        session.add(
            TaxonomyTerm(
                kind="role",
                key="backend",
                label="Backend Engineer",
                parent_key="software_development",
            )
        )
        session.commit()

        backend = session.get(TaxonomyTerm, ("role", "backend"))
        assert backend is not None
        assert backend.parent_key == "software_development"
