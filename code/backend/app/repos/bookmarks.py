"""Bookmarks repository — DB ops on the `bookmarks` table."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.bookmark import Bookmark
from app.models.tool import Tool


def add_bookmark(session: Session, *, user_id: str, tool_slug: str) -> Bookmark | None:
    """Idempotent insert. Returns the row.

    Returns the existing row when a duplicate insert races (composite PK
    rejects); never raises for "already bookmarked". The caller commits.
    """
    existing = session.get(Bookmark, (user_id, tool_slug))
    if existing is not None:
        return existing

    sp = session.begin_nested()
    try:
        row = Bookmark(user_id=user_id, tool_slug=tool_slug)
        session.add(row)
        session.flush()
    except IntegrityError:
        sp.rollback()
        return session.get(Bookmark, (user_id, tool_slug))
    else:
        sp.commit()
        return row


def remove_bookmark(session: Session, *, user_id: str, tool_slug: str) -> bool:
    """Delete one bookmark. Returns True if a row was deleted, False if it
    wasn't there. Caller commits."""
    row = session.get(Bookmark, (user_id, tool_slug))
    if row is None:
        return False
    session.delete(row)
    session.flush()
    return True


def list_user_bookmarks_with_tools(
    session: Session, *, user_id: str
) -> list[tuple[Bookmark, Tool]]:
    """Return the user's bookmarks with their joined Tool, sorted by
    recency (matches SC-014's default 'Recently saved' tab; FE may resort
    client-side).
    """
    stmt = (
        select(Bookmark, Tool)
        .join(Tool, Tool.slug == Bookmark.tool_slug)
        .where(Bookmark.user_id == user_id)
        .order_by(Bookmark.created_at.desc())
    )
    return [(bm, tool) for bm, tool in session.execute(stmt).all()]


def tool_exists(session: Session, *, tool_slug: str) -> bool:
    return session.get(Tool, tool_slug) is not None


__all__ = [
    "add_bookmark",
    "list_user_bookmarks_with_tools",
    "remove_bookmark",
    "tool_exists",
]
