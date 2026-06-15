"""bookmarks table

Composite PK (user_id, tool_slug). Both FKs ON DELETE CASCADE so:
  - GDPR hard-delete of a user takes their bookmarks with it
  - retracting a tool from the catalog cleans up dangling bookmarks

Revision ID: 20260613_0006
Revises: 20260613_0005
Create Date: 2026-06-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260613_0006"
down_revision: str | None = "20260613_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "bookmarks",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("tool_slug", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id", "tool_slug"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            ondelete="CASCADE",
            name="fk_bookmarks_user",
        ),
        sa.ForeignKeyConstraint(
            ["tool_slug"],
            ["tools.slug"],
            ondelete="CASCADE",
            name="fk_bookmarks_tool",
        ),
    )
    # Per-user list endpoint sorts by recency (SC-014 "Recently saved" tab);
    # this composite index covers it without scanning.
    op.create_index(
        "ix_bookmarks_user_created",
        "bookmarks",
        ["user_id", sa.text("created_at DESC")],
    )
    # Per-tool reverse lookup (e.g. analytics, future "X users bookmarked
    # this" surface).
    op.create_index("ix_bookmarks_tool_slug", "bookmarks", ["tool_slug"])


def downgrade() -> None:
    op.drop_index("ix_bookmarks_tool_slug", table_name="bookmarks")
    op.drop_index("ix_bookmarks_user_created", table_name="bookmarks")
    op.drop_table("bookmarks")
