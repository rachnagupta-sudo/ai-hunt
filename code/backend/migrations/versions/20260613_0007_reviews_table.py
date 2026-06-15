"""reviews table

Per project overview §6a. Both FKs ON DELETE CASCADE so:
  - GDPR hard-delete of a user takes their reviews with it
  - a tool retraction cleans up dangling reviews

Revision ID: 20260613_0007
Revises: 20260613_0006
Create Date: 2026-06-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260613_0007"
down_revision: str | None = "20260613_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "reviews",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("tool_slug", sa.String(length=64), nullable=False),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("productivity_gain_hours", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "hidden",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            ondelete="CASCADE",
            name="fk_reviews_user",
        ),
        sa.ForeignKeyConstraint(
            ["tool_slug"],
            ["tools.slug"],
            ondelete="CASCADE",
            name="fk_reviews_tool",
        ),
        sa.CheckConstraint("stars BETWEEN 1 AND 5", name="ck_reviews_stars_range"),
        sa.CheckConstraint(
            "productivity_gain_hours IS NULL OR productivity_gain_hours >= 0",
            name="ck_reviews_productivity_nonneg",
        ),
    )

    # Per project overview §6b: btree on (tool_slug, created_at DESC) — the
    # SC-008 reviews tab pagination key.
    op.create_index(
        "ix_reviews_tool_created",
        "reviews",
        ["tool_slug", sa.text("created_at DESC")],
    )
    # Per-user fetch (account page, GDPR audit) and the cascade traversal.
    op.create_index("ix_reviews_user_id", "reviews", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_reviews_user_id", table_name="reviews")
    op.drop_index("ix_reviews_tool_created", table_name="reviews")
    op.drop_table("reviews")
