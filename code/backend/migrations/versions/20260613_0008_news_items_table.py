"""news_items table

Curated AI-news feed (SC-013, FR-15). useful_label is a 3-state string
('yes' / 'skeptical' / 'overhyped') with a check constraint — the spec
overview §6a typed it as bool, but SC-013's UX explicitly shows three
states and is the more recent source.

Optional tool_slug FK ON DELETE SET NULL so a tool retraction doesn't drop
the news entry that recorded the launch event.

Revision ID: 20260613_0008
Revises: 20260613_0007
Create Date: 2026-06-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260613_0008"
down_revision: str | None = "20260613_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "news_items",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("launched_date", sa.Date(), nullable=False),
        sa.Column("source_url", sa.String(length=2048), nullable=False),
        sa.Column("useful_label", sa.String(length=16), nullable=False),
        sa.Column("tool_slug", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["tool_slug"],
            ["tools.slug"],
            ondelete="SET NULL",
            name="fk_news_items_tool",
        ),
        sa.CheckConstraint(
            "useful_label IN ('yes', 'skeptical', 'overhyped')",
            name="ck_news_items_useful_label",
        ),
    )

    # Reverse-chron pagination key. (launched_date, id) keeps the cursor
    # stable when two items share a date.
    op.create_index(
        "ix_news_items_launched_date_desc",
        "news_items",
        [sa.text("launched_date DESC"), sa.text("id DESC")],
    )
    # Per-tool reverse lookup (SC-008 may surface "news mentioning this tool").
    op.create_index("ix_news_items_tool_slug", "news_items", ["tool_slug"])


def downgrade() -> None:
    op.drop_index("ix_news_items_tool_slug", table_name="news_items")
    op.drop_index("ix_news_items_launched_date_desc", table_name="news_items")
    op.drop_table("news_items")
