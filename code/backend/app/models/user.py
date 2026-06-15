from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class User(Base):
    """A platform user, mirrored from Clerk.

    `user_id` is the PK and stores the Clerk subject (`user_xxx`) so we don't
    juggle a second surrogate key. We never delete rows on account deletion —
    we set `deleted_at` and a daily job hard-deletes after 30 days (GDPR
    cascade is owned by E02-Th03-S01-T03).
    """

    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User user_id={self.user_id!r} email={self.email!r}>"
