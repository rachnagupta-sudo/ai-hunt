"""Seed-pipeline tests.

Covers tools.seed (E03-Th01-S01-T03), taxonomy.seed (DB mirror of the
editorial JSON), and the cross-loader pipeline order in __main__.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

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


# ---------------------------------------------------------------------------
# tools.seed
# ---------------------------------------------------------------------------


def test_tools_seed_loads_inline_fixture(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.tool import Tool
    from app.seed.tools import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        n = seed(session)
        session.commit()

    assert n >= 2  # in-tree stub fixture has 2 items
    with Session(engine) as session:
        cursor = session.get(Tool, "cursor")
        assert cursor is not None
        assert cursor.name == "Cursor"
        assert cursor.category == "ide"
        assert cursor.score_trust == 88
        assert cursor.alternatives == ["copilot", "windsurf"]
        assert cursor.visibility_tier == "standard"


def test_tools_seed_idempotent_by_slug(alembic_cfg: Config, tmp_path: Path) -> None:
    command.upgrade(alembic_cfg, "head")

    fixture = tmp_path / "tools.json"
    fixture.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "slug": "cursor",
                        "name": "Cursor",
                        "category": "ide",
                        "description": "",
                        "pros": [],
                        "cons": [],
                        "pricing": {},
                        "free_tier": True,
                        "roles": [],
                        "tasks": [],
                        "priorities": [],
                        "score_trust": 80,
                        "score_productivity": 80,
                        "score_ease": 80,
                        "alternatives": [],
                        "website_url": "",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    from app.models.tool import Tool
    from app.seed.tools import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        seed(session, path=fixture)
        session.commit()
        seed(session, path=fixture)
        session.commit()
        rows = session.query(Tool).all()
        assert len(rows) == 1


def test_tools_seed_updates_existing(alembic_cfg: Config, tmp_path: Path) -> None:
    """Editorial bumps the trust score; next seed run reflects it."""
    command.upgrade(alembic_cfg, "head")

    fixture = tmp_path / "tools.json"

    def _write(score: int, name: str = "Cursor") -> None:
        fixture.write_text(
            json.dumps(
                {
                    "items": [
                        {
                            "slug": "cursor",
                            "name": name,
                            "category": "ide",
                            "description": "",
                            "pros": [],
                            "cons": [],
                            "pricing": {},
                            "free_tier": True,
                            "roles": [],
                            "tasks": [],
                            "priorities": [],
                            "score_trust": score,
                            "score_productivity": 80,
                            "score_ease": 80,
                            "alternatives": [],
                            "website_url": "",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

    from app.models.tool import Tool
    from app.seed.tools import seed

    engine = _engine(alembic_cfg)
    _write(70)
    with Session(engine) as session:
        seed(session, path=fixture)
        session.commit()

    _write(95, name="Cursor (renamed)")
    with Session(engine) as session:
        seed(session, path=fixture)
        session.commit()
        row = session.query(Tool).one()
        assert row.score_trust == 95
        assert row.name == "Cursor (renamed)"


@pytest.mark.parametrize(
    "patch,description",
    [
        ({"score_trust": 200}, "out-of-range trust score"),
        ({"score_productivity": -5}, "negative productivity score"),
        ({"visibility_tier": "weird_value"}, "invalid visibility tier"),
    ],
)
def test_tools_seed_rejects_invalid_payload(
    alembic_cfg: Config, tmp_path: Path, patch: dict, description: str
) -> None:
    command.upgrade(alembic_cfg, "head")

    base = {
        "slug": "x",
        "name": "X",
        "category": "ide",
        "description": "",
        "pros": [],
        "cons": [],
        "pricing": {},
        "free_tier": False,
        "roles": [],
        "tasks": [],
        "priorities": [],
        "score_trust": 80,
        "score_productivity": 80,
        "score_ease": 80,
        "alternatives": [],
        "website_url": "",
    }
    base.update(patch)

    fixture = tmp_path / "tools.json"
    fixture.write_text(json.dumps({"items": [base]}), encoding="utf-8")

    from app.seed.tools import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session, pytest.raises(ValueError):
        seed(session, path=fixture)


def test_tools_seed_rejects_missing_required_key(alembic_cfg: Config, tmp_path: Path) -> None:
    command.upgrade(alembic_cfg, "head")

    fixture = tmp_path / "tools.json"
    fixture.write_text(
        json.dumps({"items": [{"slug": "x", "name": "X"}]}),
        encoding="utf-8",
    )

    from app.seed.tools import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session, pytest.raises(ValueError):
        seed(session, path=fixture)


# ---------------------------------------------------------------------------
# taxonomy.seed
# ---------------------------------------------------------------------------


def test_taxonomy_seed_populates_db(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.taxonomy import TaxonomyTerm
    from app.seed.taxonomy import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        n = seed(session)
        session.commit()
        rows = session.query(TaxonomyTerm).all()

    # 14 departments + 84 roles (6 per dept) + 56 tasks + 8 priorities = 162
    assert n == len(rows)
    assert len(rows) > 100  # sanity floor

    kinds = {r.kind for r in rows}
    assert kinds == {"department", "role", "task", "priority"}


def test_taxonomy_seed_role_links_to_department(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.taxonomy import TaxonomyTerm
    from app.seed.taxonomy import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        seed(session)
        session.commit()

        backend_role = session.get(TaxonomyTerm, ("role", "backend"))
        assert backend_role is not None
        assert backend_role.parent_key == "software_development"


def test_taxonomy_seed_idempotent(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.taxonomy import TaxonomyTerm
    from app.seed.taxonomy import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        n1 = seed(session)
        session.commit()
        before = session.query(TaxonomyTerm).count()

        n2 = seed(session)
        session.commit()
        after = session.query(TaxonomyTerm).count()

    assert n1 == n2
    assert before == after


# ---------------------------------------------------------------------------
# Pipeline (__main__) — order matters
# ---------------------------------------------------------------------------


def test_full_pipeline_runs_in_dependency_order(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.news import NewsItem
    from app.models.taxonomy import TaxonomyTerm
    from app.models.tool import Tool
    from app.seed import news, taxonomy, tools

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        taxonomy.seed(session)
        session.commit()
        tools.seed(session)
        session.commit()
        news.seed(session)
        session.commit()

        assert session.query(TaxonomyTerm).count() > 0
        assert session.query(Tool).count() >= 2
        assert session.query(NewsItem).count() >= 1
