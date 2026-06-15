from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Bookmark(Base):
    """A user's saved tool — composite PK (user_id, tool_slug).

    Both FKs cascade on delete so the GDPR hard-delete and a tool retraction
    both clean up bookmarks without an orphan-row problem.
    """

    __tablename__ = "bookmarks"

    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    tool_slug: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("tools.slug", ondelete="CASCADE"),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Bookmark user_id={self.user_id!r} tool_slug={self.tool_slug!r}>"
