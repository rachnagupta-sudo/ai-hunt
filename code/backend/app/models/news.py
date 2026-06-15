from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# SC-013's "useful?" gate has three values: Yes / Skeptical / Overhyped.
# Project overview §6a calls the column `useful_label` and types it `bool`,
# but the SC-013 spec is more recent and editorial — it's three states. We
# model as a small enum-shaped string with a check constraint so the data
# stays clean either way.
USEFUL_LABELS = ("yes", "skeptical", "overhyped")


class NewsItem(Base):
    """A curated news item — one new AI tool / launch per row.

    Seeded from `data/news.json` on each deploy (loader lands later in this
    story). Optional `tool_slug` link if the item references a tool already
    in our catalog — drives SC-013's "tool slug chip" → SC-008 nav.
    """

    __tablename__ = "news_items"
    __table_args__ = (
        CheckConstraint(
            "useful_label IN ('yes', 'skeptical', 'overhyped')",
            name="ck_news_items_useful_label",
        ),
        # Pagination index for SC-013's reverse-chron feed.
        Index("ix_news_items_launched_date_desc", "launched_date", "id"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    launched_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    useful_label: Mapped[str] = mapped_column(String(16), nullable=False)
    # Optional link to a catalogued tool (SC-013 "tool slug chip"). NULLable;
    # ON DELETE SET NULL so a tool retraction doesn't drop news rows that
    # legitimately reference the launch event.
    tool_slug: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("tools.slug", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<NewsItem id={self.id} title={self.title!r}>"
