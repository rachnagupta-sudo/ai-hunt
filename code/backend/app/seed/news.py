"""Seed loader for news_items.

Idempotent: upserts by `source_url`. Editorial edits to `data/news.json`
show up on the next `python -m app.seed.news` run without producing
duplicates.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.news import USEFUL_LABELS
from app.repos.news import upsert_news_item

log = get_logger("app.seed.news")

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "news.json"


def _validate_item(item: dict[str, Any]) -> None:
    required = {"title", "summary", "launched_date", "source_url", "useful_label"}
    missing = required - set(item)
    if missing:
        raise ValueError(f"news item missing keys: {sorted(missing)}")
    if item["useful_label"] not in USEFUL_LABELS:
        raise ValueError(f"useful_label {item['useful_label']!r} not in {USEFUL_LABELS}")


def seed(session: Session, *, path: Path = DATA_PATH) -> int:
    """Read `data/news.json`, upsert each item by source_url. Returns the
    number of rows touched. Caller commits."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw.get("items", [])
    log.info("seed.news.start", path=str(path), count=len(items))

    for item in items:
        _validate_item(item)
        upsert_news_item(
            session,
            title=item["title"],
            summary=item.get("summary", ""),
            launched_date=date.fromisoformat(item["launched_date"]),
            source_url=item["source_url"],
            useful_label=item["useful_label"],
            tool_slug=item.get("tool_slug"),
        )

    log.info("seed.news.done", count=len(items))
    return len(items)


def main() -> None:  # pragma: no cover
    """`python -m app.seed.news` entrypoint."""
    from app.core.logging import configure_logging
    from app.db import SessionLocal

    configure_logging()
    with SessionLocal() as session:
        n = seed(session)
        session.commit()
        log.info("seed.news.committed", count=n)


if __name__ == "__main__":  # pragma: no cover
    main()


__all__ = ["main", "seed"]
