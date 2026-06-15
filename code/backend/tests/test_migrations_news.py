"""Verify the news_items migration + seed loader."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect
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


def test_news_items_schema(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    insp = inspect(_engine(alembic_cfg))
    assert "news_items" in insp.get_table_names()

    cols = {c["name"]: c for c in insp.get_columns("news_items")}
    assert set(cols) == {
        "id",
        "title",
        "summary",
        "launched_date",
        "source_url",
        "useful_label",
        "tool_slug",
        "created_at",
    }
    assert cols["tool_slug"]["nullable"] is True

    indexes = {ix["name"] for ix in insp.get_indexes("news_items")}
    assert "ix_news_items_launched_date_desc" in indexes
    assert "ix_news_items_tool_slug" in indexes


def test_useful_label_check_constraint(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from sqlalchemy.exc import IntegrityError

    from app.models.news import NewsItem

    with Session(_engine(alembic_cfg)) as session:
        session.add(
            NewsItem(
                title="bad",
                summary="",
                launched_date=date(2026, 1, 1),
                source_url="https://example.com/bad",
                useful_label="garbage",  # not in {yes,skeptical,overhyped}
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()


def test_tool_slug_set_null_on_tool_delete(alembic_cfg: Config) -> None:
    """Retracting a tool must NOT drop news items that reference it — the
    news entry exists independently of the catalog row."""
    command.upgrade(alembic_cfg, "head")

    from app.models.news import NewsItem
    from app.models.tool import Tool

    with Session(_engine(alembic_cfg)) as session:
        session.add(
            Tool(
                slug="cursor",
                name="Cursor",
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
        session.flush()
        session.add(
            NewsItem(
                title="Cursor 1.0",
                summary="",
                launched_date=date(2026, 6, 8),
                source_url="https://www.cursor.com/blog/1-0",
                useful_label="yes",
                tool_slug="cursor",
            )
        )
        session.commit()

        t = session.get(Tool, "cursor")
        assert t is not None
        session.delete(t)
        session.commit()

        rows = session.query(NewsItem).all()
        assert len(rows) == 1
        assert rows[0].tool_slug is None


def test_seed_loads_data_news_json(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.news import NewsItem
    from app.seed.news import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        n = seed(session)
        session.commit()

    assert n >= 3  # the in-tree fixture has 3 items
    with Session(engine) as session:
        rows = session.query(NewsItem).all()
        assert len(rows) == n
        labels = {r.useful_label for r in rows}
        assert labels.issubset({"yes", "skeptical", "overhyped"})


def test_seed_idempotent_by_source_url(alembic_cfg: Config, tmp_path: Path) -> None:
    """Running the seed twice must NOT duplicate rows."""
    command.upgrade(alembic_cfg, "head")

    fixture = tmp_path / "news.json"
    fixture.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "title": "Original",
                        "summary": "First version",
                        "launched_date": "2026-06-10",
                        "source_url": "https://example.com/x",
                        "useful_label": "yes",
                        "tool_slug": None,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    from app.models.news import NewsItem
    from app.seed.news import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        seed(session, path=fixture)
        session.commit()
        seed(session, path=fixture)
        session.commit()
        rows = session.query(NewsItem).all()
        assert len(rows) == 1


def test_seed_updates_existing_row_on_edit(alembic_cfg: Config, tmp_path: Path) -> None:
    """Re-running with edited title for the same source_url updates in-place."""
    command.upgrade(alembic_cfg, "head")

    fixture = tmp_path / "news.json"

    def _write(title: str, label: str) -> None:
        fixture.write_text(
            json.dumps(
                {
                    "items": [
                        {
                            "title": title,
                            "summary": "",
                            "launched_date": "2026-06-10",
                            "source_url": "https://example.com/x",
                            "useful_label": label,
                            "tool_slug": None,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )

    from app.models.news import NewsItem
    from app.seed.news import seed

    engine = _engine(alembic_cfg)
    _write("Original title", "yes")
    with Session(engine) as session:
        seed(session, path=fixture)
        session.commit()

    _write("Edited title", "skeptical")
    with Session(engine) as session:
        seed(session, path=fixture)
        session.commit()
        rows = session.query(NewsItem).all()
        assert len(rows) == 1
        assert rows[0].title == "Edited title"
        assert rows[0].useful_label == "skeptical"


def test_seed_rejects_invalid_useful_label(alembic_cfg: Config, tmp_path: Path) -> None:
    command.upgrade(alembic_cfg, "head")

    fixture = tmp_path / "news.json"
    fixture.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "title": "Bad",
                        "summary": "",
                        "launched_date": "2026-06-10",
                        "source_url": "https://example.com/x",
                        "useful_label": "garbage",
                        "tool_slug": None,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    from app.seed.news import seed

    engine = _engine(alembic_cfg)
    with Session(engine) as session, pytest.raises(ValueError):
        seed(session, path=fixture)


def test_list_news_reverse_chron(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")

    from app.models.news import NewsItem
    from app.repos.news import list_news

    engine = _engine(alembic_cfg)
    with Session(engine) as session:
        for d, t in [
            (date(2026, 1, 1), "old"),
            (date(2026, 6, 10), "new"),
            (date(2026, 3, 5), "mid"),
        ]:
            session.add(
                NewsItem(
                    title=t,
                    summary="",
                    launched_date=d,
                    source_url=f"https://example.com/{t}",
                    useful_label="yes",
                )
            )
        session.commit()

        rows = list_news(session, limit=10)
        titles = [r.title for r in rows]
        assert titles == ["new", "mid", "old"]


def test_downgrade_drops_table(alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "20260613_0007")

    insp = inspect(_engine(alembic_cfg))
    assert "news_items" not in insp.get_table_names()
