from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class AuditLog(Base):
    """Append-only audit trail.

    Per project overview retention policy: kept 365 days, then a daily job
    deletes rows older than that. Schema mirrors the architecture's
    `audit_log` entity: id, user_id (nullable for anonymous events), event,
    meta (jsonb), created_at.
    """

    __tablename__ = "audit_log"

    # BigInteger on Postgres (real bigserial); plain Integer on SQLite so
    # autoincrement actually works on the test DB.
    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    event: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    meta: Mapped[dict[str, Any]] = mapped_column(
        JSONB().with_variant(JSON(), "sqlite"),
        nullable=False,
        default=dict,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AuditLog id={self.id} event={self.event!r} user_id={self.user_id!r}>"
