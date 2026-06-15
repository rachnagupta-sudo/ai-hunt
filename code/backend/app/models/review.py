from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Review(Base):
    """Community review on a single tool.

    Per project overview §6a: id (PK), user_id (FK), tool_slug (FK),
    stars (1–5), text, productivity_gain_hours (nullable), created_at,
    hidden (bool — moderation soft-delete).

    Both FKs cascade on delete so the GDPR hard-delete of a user takes
    their reviews with it (closing another leg of the cascade the
    hard-delete cron docstring flagged), and a tool retraction tidies up.
    """

    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("stars BETWEEN 1 AND 5", name="ck_reviews_stars_range"),
        CheckConstraint(
            "productivity_gain_hours IS NULL OR productivity_gain_hours >= 0",
            name="ck_reviews_productivity_nonneg",
        ),
    )

    # BigInteger on Postgres (real bigserial); plain Integer on SQLite so
    # autoincrement actually works on the test DB. Same trick as audit_log.
    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    tool_slug: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("tools.slug", ondelete="CASCADE"),
        nullable=False,
    )
    stars: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    productivity_gain_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    hidden: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Review id={self.id} user_id={self.user_id!r} tool_slug={self.tool_slug!r}>"
