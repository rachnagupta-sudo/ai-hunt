"""News-items repository — DB ops on `news_items`."""

from __future__ import annotations

from datetime import date as date_type

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.news import NewsItem


def list_news(session: Session, *, limit: int = 20, before_id: int | None = None) -> list[NewsItem]:
    """Reverse-chron feed (launched_date DESC, id DESC). Keyset pagination:
    `before_id` is the id of the last item on the previous page; we return
    items strictly "after" that one in the (launched_date, id) sort order.

    The composite key is required because launched_date isn't unique —
    multiple launches can share a date. Stable cursor across inserts.
    """
    stmt = select(NewsItem).order_by(NewsItem.launched_date.desc(), NewsItem.id.desc())

    if before_id is not None:
        anchor = session.get(NewsItem, before_id)
        if anchor is not None:
            # Tuple-keyset: pages strictly after the anchor in DESC order.
            # SQL: (launched_date, id) < (anchor.launched_date, anchor.id)
            stmt = stmt.where(
                (NewsItem.launched_date < anchor.launched_date)
                | ((NewsItem.launched_date == anchor.launched_date) & (NewsItem.id < anchor.id))
            )
        else:
            # Anchor doesn't exist — caller passed a stale cursor. Return
            # an empty page rather than the whole feed.
            return []

    return list(session.scalars(stmt.limit(limit)))


def upsert_news_item(
    session: Session,
    *,
    title: str,
    summary: str,
    launched_date: date_type,
    source_url: str,
    useful_label: str,
    tool_slug: str | None,
) -> NewsItem:
    """Insert-or-update by source_url (the natural key from data/news.json).

    The seed loader calls this on every deploy so editorial edits show up
    without producing duplicate rows.
    """
    existing = session.scalar(select(NewsItem).where(NewsItem.source_url == source_url))
    if existing is None:
        existing = NewsItem(
            title=title,
            summary=summary,
            launched_date=launched_date,
            source_url=source_url,
            useful_label=useful_label,
            tool_slug=tool_slug,
        )
        session.add(existing)
    else:
        existing.title = title
        existing.summary = summary
        existing.launched_date = launched_date
        existing.useful_label = useful_label
        existing.tool_slug = tool_slug
    session.flush()
    return existing


__all__ = ["list_news", "upsert_news_item"]
