"""taxonomy: drop the self-FK on parent_key

The original migration (20260613_0004) declared
  parent_key VARCHAR(64) REFERENCES taxonomy(key) ON DELETE SET NULL

But the table's PK is composite (kind, key), so a single-column FK to
`key` has no unique target — every INSERT raised
  'foreign key mismatch - "taxonomy" referencing "taxonomy"'

The seed loader (E03-Th01-S01-T03) tripped over this immediately. The FK
isn't load-bearing — the validation-bearing copy of the taxonomy lives
in `data/taxonomy.json` (`app.taxonomy.get_taxonomy()`), and the column
is purely a join hint. Dropping it.

The redundant `uq_taxonomy_kind_key` unique constraint also goes — it
was a duplicate of the composite PK.

Revision ID: 20260615_0009
Revises: 20260613_0008
Create Date: 2026-06-15
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260615_0009"
down_revision: str | None = "20260613_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # batch_alter_table is required on SQLite for any constraint change.
    # No-op on Postgres; just gives us a portable code path.
    with op.batch_alter_table("taxonomy") as batch:
        batch.drop_constraint("fk_taxonomy_parent", type_="foreignkey")
        batch.drop_constraint("uq_taxonomy_kind_key", type_="unique")


def downgrade() -> None:
    with op.batch_alter_table("taxonomy") as batch:
        batch.create_unique_constraint("uq_taxonomy_kind_key", ["kind", "key"])
        batch.create_foreign_key(
            "fk_taxonomy_parent",
            "taxonomy",
            ["parent_key"],
            ["key"],
            ondelete="SET NULL",
        )


def _strip_drop_index_for_test_compat() -> None:  # pragma: no cover
    """Marker so future readers don't accidentally re-add the FK without
    fixing the underlying composite-PK issue."""
