"""tools + taxonomy tables

Catalog row + DB-side taxonomy. text[] columns on Postgres + GIN indexes
for the recommender pre-filter (per project overview §6b); JSON variant on
SQLite so migration tests stay portable.

Revision ID: 20260613_0004
Revises: 20260612_0003
Create Date: 2026-06-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

revision: str = "20260613_0004"
down_revision: str | None = "20260612_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _string_array() -> sa.types.TypeEngine[object]:
    return ARRAY(sa.String()).with_variant(sa.JSON(), "sqlite")


def _json_col() -> sa.types.TypeEngine[object]:
    return JSONB().with_variant(sa.JSON(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "tools",
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("pros", _string_array(), nullable=False),
        sa.Column("cons", _string_array(), nullable=False),
        sa.Column("pricing", _json_col(), nullable=False),
        sa.Column("free_tier", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("roles", _string_array(), nullable=False),
        sa.Column("tasks", _string_array(), nullable=False),
        sa.Column("priorities", _string_array(), nullable=False),
        sa.Column("score_trust", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("score_productivity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("score_ease", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("alternatives", _string_array(), nullable=False),
        sa.Column("website_url", sa.String(length=512), nullable=False, server_default=""),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("slug"),
    )

    # Btree on score_trust DESC drives the collection sort and the
    # recommender's top-N tiebreak. Created on all dialects.
    op.create_index(
        "ix_tools_score_trust_desc",
        "tools",
        [sa.text("score_trust DESC")],
    )

    # GIN indexes are Postgres-only — the recommender pre-filter uses them
    # for `roles && :user_roles` containment lookups. Skipped on SQLite
    # (it doesn't have GIN; the migration test runs on SQLite).
    bind = op.get_bind() if not context.is_offline_mode() else None
    is_pg = bind is not None and bind.dialect.name == "postgresql"
    if is_pg:
        op.create_index("ix_tools_roles_gin", "tools", ["roles"], postgresql_using="gin")
        op.create_index("ix_tools_tasks_gin", "tools", ["tasks"], postgresql_using="gin")
        op.create_index("ix_tools_priorities_gin", "tools", ["priorities"], postgresql_using="gin")

    # taxonomy table — DB mirror of data/taxonomy.json.
    op.create_table(
        "taxonomy",
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=128), nullable=False),
        sa.Column("parent_key", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("kind", "key"),
        sa.UniqueConstraint("kind", "key", name="uq_taxonomy_kind_key"),
        sa.ForeignKeyConstraint(
            ["parent_key"],
            ["taxonomy.key"],
            ondelete="SET NULL",
            name="fk_taxonomy_parent",
        ),
    )
    op.create_index("ix_taxonomy_parent_key", "taxonomy", ["parent_key"])


def downgrade() -> None:
    op.drop_index("ix_taxonomy_parent_key", table_name="taxonomy")
    op.drop_table("taxonomy")

    bind = op.get_bind() if not context.is_offline_mode() else None
    is_pg = bind is not None and bind.dialect.name == "postgresql"
    if is_pg:
        op.drop_index("ix_tools_priorities_gin", table_name="tools")
        op.drop_index("ix_tools_tasks_gin", table_name="tools")
        op.drop_index("ix_tools_roles_gin", table_name="tools")
    op.drop_index("ix_tools_score_trust_desc", table_name="tools")
    op.drop_table("tools")
