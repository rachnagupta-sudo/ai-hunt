from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# Postgres native types in prod, JSON variants on SQLite for hermetic tests.
_StringArray = ARRAY(String).with_variant(JSON, "sqlite")
_JSONColumn = JSONB().with_variant(JSON, "sqlite")


class Tool(Base):
    """Catalog row, seeded from `data/tools.json` on each deploy.

    See project overview §6a — `tools` is the recommender's read-side. The
    GIN indexes on roles/tasks/priorities are added in the migration; the
    ORM doesn't need to know about them.
    """

    __tablename__ = "tools"

    slug: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    pros: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)
    cons: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)

    pricing: Mapped[dict[str, Any]] = mapped_column(_JSONColumn, nullable=False, default=dict)
    free_tier: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    roles: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)
    tasks: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)
    priorities: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)

    score_trust: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score_productivity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score_ease: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    alternatives: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)
    website_url: Mapped[str] = mapped_column(String(512), nullable=False, default="")

    # Editorial visibility tier (FR-20). v1 values:
    #   'standard'  — default; no badge
    #   'overhyped' — editorial flag; FE renders the "Overhyped" badge
    #   'featured'  — promoted in collections (reserved for E05; harmless now)
    # Stored as a free string (not an enum) so editorial can introduce new
    # tiers via tools.json edits without a schema migration.
    visibility_tier: Mapped[str] = mapped_column(
        String(32), nullable=False, default="standard", server_default="standard"
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Tool slug={self.slug!r} name={self.name!r}>"
