from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class TaxonomyTerm(Base):
    """A single taxonomy term.

    Loaded from `data/taxonomy.json` on each deploy via
    `python -m app.seed.taxonomy`. The validation-bearing copy stays in
    JSON (`app.taxonomy.get_taxonomy()`); this table exists so future
    joins against tools/profiles can be done in SQL.

    Composite PK (kind, key) — the same key may legitimately exist
    across kinds (e.g., 'data_analysis' is both a task key and a
    department key).

    `parent_key` records the parent (a role's department, etc.) as a
    string reference, NOT a foreign key. The PK is composite (kind, key),
    so a single-column FK to `key` doesn't have a unique target —
    declaring it produced a 'foreign key mismatch' on insert. Editorial
    correctness is enforced by the JSON-side validator; this column is
    a join hint only.
    """

    __tablename__ = "taxonomy"

    kind: Mapped[str] = mapped_column(String(16), primary_key=True)  # department|role|task|priority
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(128), nullable=False)
    parent_key: Mapped[str | None] = mapped_column(String(64), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<TaxonomyTerm kind={self.kind!r} key={self.key!r}>"
