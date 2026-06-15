"""Seed loader for the `tools` table.

Reads `data/tools.json` and upserts each item by slug. Idempotent —
editorial edits to `tools.json` show up on the next `python -m app.seed`
run without producing duplicates.

The default fixture in-tree is a 2-tool stub for tests; real curation
(>=40 entries) is editorial (E03-Th01-S01-T02 [human]).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.repos.tools import upsert_tool

log = get_logger("app.seed.tools")

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "tools.json"

REQUIRED_KEYS = {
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
}

VALID_VISIBILITY_TIERS = {"standard", "overhyped", "featured"}


def _validate_item(item: dict[str, Any]) -> None:
    missing = REQUIRED_KEYS - set(item)
    if missing:
        raise ValueError(f"tool item missing keys: {sorted(missing)}")

    # Editorial scores are 0..100 in the contract.
    for key in ("score_trust", "score_productivity", "score_ease"):
        v = item[key]
        if not isinstance(v, int) or not 0 <= v <= 100:
            raise ValueError(f"{key}={v!r} must be int 0..100")

    tier = item.get("visibility_tier", "standard")
    if tier not in VALID_VISIBILITY_TIERS:
        raise ValueError(
            f"visibility_tier {tier!r} not in {sorted(VALID_VISIBILITY_TIERS)}",
        )


def seed(session: Session, *, path: Path = DATA_PATH) -> int:
    """Read `data/tools.json`, upsert each item by slug. Returns the
    number of rows touched. Caller commits."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw.get("items", [])
    log.info("seed.tools.start", path=str(path), count=len(items))

    for item in items:
        _validate_item(item)
        upsert_tool(
            session,
            slug=item["slug"],
            name=item["name"],
            category=item["category"],
            description=item.get("description", ""),
            pros=item.get("pros", []),
            cons=item.get("cons", []),
            pricing=item.get("pricing", {}),
            free_tier=bool(item.get("free_tier", False)),
            roles=item.get("roles", []),
            tasks=item.get("tasks", []),
            priorities=item.get("priorities", []),
            score_trust=int(item["score_trust"]),
            score_productivity=int(item["score_productivity"]),
            score_ease=int(item["score_ease"]),
            alternatives=item.get("alternatives", []),
            website_url=item.get("website_url", ""),
            visibility_tier=item.get("visibility_tier", "standard"),
        )

    log.info("seed.tools.done", count=len(items))
    return len(items)


def main() -> None:  # pragma: no cover
    """`python -m app.seed.tools` entrypoint."""
    from app.core.logging import configure_logging
    from app.db import SessionLocal

    configure_logging()
    with SessionLocal() as session:
        n = seed(session)
        session.commit()
        log.info("seed.tools.committed", count=n)


if __name__ == "__main__":  # pragma: no cover
    main()


__all__ = ["main", "seed"]
