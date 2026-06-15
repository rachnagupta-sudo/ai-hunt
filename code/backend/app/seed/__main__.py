"""`python -m app.seed` — runs every seed loader in dependency order.

Order matters:
  1. taxonomy — populates the `taxonomy` table from `data/taxonomy.json`
  2. tools    — populates `tools` from `data/tools.json`. Tools may
                reference role/task/priority keys; those exist after step 1.
  3. news     — populates `news_items` from `data/news.json`. News
                rows can reference a tool_slug; that exists after step 2.

Each step commits its own transaction so a failure in step N leaves
steps 1..N-1 visible (helps debugging without re-running everything).
"""

from __future__ import annotations

import sys

from app.core.logging import configure_logging, get_logger
from app.db import SessionLocal
from app.seed import news, taxonomy, tools

log = get_logger("app.seed")


def main() -> int:
    configure_logging()
    log.info("seed.pipeline.start")

    total = 0
    with SessionLocal() as session:
        try:
            total += taxonomy.seed(session)
            session.commit()
            log.info("seed.pipeline.taxonomy_committed")

            total += tools.seed(session)
            session.commit()
            log.info("seed.pipeline.tools_committed")

            total += news.seed(session)
            session.commit()
            log.info("seed.pipeline.news_committed")
        except Exception:
            session.rollback()
            log.exception("seed.pipeline.failed")
            return 1

    log.info("seed.pipeline.done", total=total)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
