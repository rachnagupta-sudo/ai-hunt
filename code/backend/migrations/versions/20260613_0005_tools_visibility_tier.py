"""tools.visibility_tier column

FR-20 — editorial 'Overhyped' badge. Free-string column (default
'standard') so editorial can introduce new tiers without a schema bump.

Revision ID: 20260613_0005
Revises: 20260613_0004
Create Date: 2026-06-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260613_0005"
down_revision: str | None = "20260613_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tools",
        sa.Column(
            "visibility_tier",
            sa.String(length=32),
            nullable=False,
            server_default="standard",
        ),
    )
    # Index supports the upcoming "highest trust + non-overhyped" collection
    # filters in E05 without a follow-up migration.
    op.create_index("ix_tools_visibility_tier", "tools", ["visibility_tier"])


def downgrade() -> None:
    op.drop_index("ix_tools_visibility_tier", table_name="tools")
    op.drop_column("tools", "visibility_tier")
