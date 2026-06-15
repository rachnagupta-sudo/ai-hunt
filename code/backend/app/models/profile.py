from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# Use Postgres ARRAY(text) in production (per spec data model), but fall back
# to JSON on SQLite so migration tests + the in-memory dev path work.
# Both round-trip list[str] cleanly through SQLAlchemy.
_StringArray = ARRAY(String).with_variant(JSON, "sqlite")


class Profile(Base):
    """The user's onboarding answers — the inputs to the recommender.

    1-1 with `users` via PK = FK on user_id. Created at the end of the 4-step
    onboarding flow (E02-Th02-S01-T10) and editable later (E02-Th03-S01-T01).
    """

    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    department: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False)
    tasks: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)
    priorities: Mapped[list[str]] = mapped_column(_StringArray, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Profile user_id={self.user_id!r} department={self.department!r}>"
