"""Seed loader for the `taxonomy` DB table.

Mirrors `data/taxonomy.json` (the editorial source of truth) into the
`taxonomy` table so future SQL joins against tools/profiles are possible
without re-reading the JSON. Idempotent — upserts by (kind, key).

The validation-bearing copy of the taxonomy stays in
`app.taxonomy.get_taxonomy()`; this seeder just mirrors it into SQL.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.repos.taxonomy import upsert_taxonomy_term
from app.taxonomy import Taxonomy, get_taxonomy

log = get_logger("app.seed.taxonomy")


def seed(session: Session, *, taxonomy: Taxonomy | None = None) -> int:
    """Walk the taxonomy and upsert every term. Returns the number of
    rows touched. Caller commits.

    Order: departments first (so role rows can reference parent_key
    cleanly), then roles, then tasks, then priorities.
    """
    tx = taxonomy or get_taxonomy()
    n = 0

    for d in tx.departments:
        upsert_taxonomy_term(session, kind="department", key=d.key, label=d.label)
        n += 1
        for r in d.roles:
            upsert_taxonomy_term(
                session,
                kind="role",
                key=r.key,
                label=r.label,
                parent_key=d.key,
            )
            n += 1

    for t in tx.tasks:
        upsert_taxonomy_term(session, kind="task", key=t.key, label=t.label)
        n += 1

    for p in tx.priorities:
        upsert_taxonomy_term(session, kind="priority", key=p.key, label=p.label)
        n += 1

    log.info("seed.taxonomy.done", count=n)
    return n


def main() -> None:  # pragma: no cover
    from app.core.logging import configure_logging
    from app.db import SessionLocal

    configure_logging()
    with SessionLocal() as session:
        n = seed(session)
        session.commit()
        log.info("seed.taxonomy.committed", count=n)


if __name__ == "__main__":  # pragma: no cover
    main()


__all__ = ["main", "seed"]
