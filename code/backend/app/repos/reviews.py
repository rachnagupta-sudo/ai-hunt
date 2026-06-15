"""Reviews repository — DB ops on the `reviews` table."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.review import Review


def add_review(
    session: Session,
    *,
    user_id: str,
    tool_slug: str,
    stars: int,
    text: str,
    productivity_gain_hours: int | None,
) -> Review:
    """Insert one review. Caller commits."""
    row = Review(
        user_id=user_id,
        tool_slug=tool_slug,
        stars=stars,
        text=text,
        productivity_gain_hours=productivity_gain_hours,
    )
    session.add(row)
    session.flush()
    return row


def list_visible_for_tool(
    session: Session, *, tool_slug: str, limit: int = 50, offset: int = 0
) -> list[Review]:
    """Reviews on a tool, newest first, hidden rows excluded.

    Indexed by ix_reviews_tool_created so this stays O(limit) even at
    catalog scale.
    """
    stmt = (
        select(Review)
        .where(Review.tool_slug == tool_slug)
        .where(Review.hidden.is_(False))
        .order_by(Review.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(stmt))


__all__ = ["add_review", "list_visible_for_tool"]
