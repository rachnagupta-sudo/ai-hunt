"""Taxonomy repository — DB ops on the `taxonomy` table.

Mirrors `data/taxonomy.json` (the editorial source of truth) into the DB
on each deploy. The validation-bearing copy stays in `app.taxonomy`; this
table exists so future SQL joins against tools/profiles are possible.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.taxonomy import TaxonomyTerm


def upsert_taxonomy_term(
    session: Session,
    *,
    kind: str,
    key: str,
    label: str,
    parent_key: str | None = None,
) -> TaxonomyTerm:
    """Insert-or-update by composite (kind, key). Caller commits."""
    existing = session.get(TaxonomyTerm, (kind, key))
    if existing is None:
        existing = TaxonomyTerm(
            kind=kind,
            key=key,
            label=label,
            parent_key=parent_key,
        )
        session.add(existing)
    else:
        existing.label = label
        existing.parent_key = parent_key
    session.flush()
    return existing


__all__ = ["upsert_taxonomy_term"]
