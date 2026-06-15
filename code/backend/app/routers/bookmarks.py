"""/api/bookmarks — POST add, DELETE remove, GET list.

Auth-scoped: user_id always comes from the verified JWT, never from the
request body or path. SC-014 binds against this.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.auth import EnsuredCurrentUserDep
from app.db import get_db
from app.repos.bookmarks import (
    add_bookmark,
    list_user_bookmarks_with_tools,
    remove_bookmark,
    tool_exists,
)
from app.schemas.bookmark import BookmarkedToolCard, BookmarkIn, BookmarksOut

router = APIRouter(prefix="/api/bookmarks", tags=["bookmarks"])


@router.get("", response_model=BookmarksOut)
def list_bookmarks(
    user: EnsuredCurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> BookmarksOut:
    """Return the caller's bookmarks, joined to Tool, sorted by recency."""
    rows = list_user_bookmarks_with_tools(db, user_id=user.user_id)
    items = [
        BookmarkedToolCard(
            tool_slug=bm.tool_slug,
            bookmarked_at=bm.created_at,
            name=t.name,
            category=t.category,
            description=t.description,
            pricing=dict(t.pricing or {}),
            free_tier=bool(t.free_tier),
            score_trust=int(t.score_trust),
            score_productivity=int(t.score_productivity),
            score_ease=int(t.score_ease),
            website_url=t.website_url,
            visibility_tier=t.visibility_tier or "standard",
        )
        for bm, t in rows
    ]
    return BookmarksOut(items=items, count=len(items))


@router.post(
    "",
    response_model=BookmarkedToolCard,
    status_code=status.HTTP_201_CREATED,
)
def create_bookmark(
    payload: BookmarkIn,
    user: EnsuredCurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> BookmarkedToolCard:
    """Bookmark a tool. Idempotent — re-bookmarking the same slug returns
    the existing row with the original timestamp (no upsert weirdness).

    404 'tool_not_found' when the slug doesn't resolve. We use
    EnsuredCurrentUserDep so a brand-new Clerk user (no users row yet)
    gets lazy-materialised before the FK check on the bookmark insert.
    """
    if not tool_exists(db, tool_slug=payload.tool_slug):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="tool_not_found",
        )

    bm = add_bookmark(db, user_id=user.user_id, tool_slug=payload.tool_slug)
    if bm is None:
        # Should be unreachable given add_bookmark's contract, but treat any
        # surprise as a 500 rather than misreporting a phantom create.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="bookmark_unavailable",
        )
    db.commit()
    db.refresh(bm)

    # Re-read the joined Tool for the response shape; cheaper than carrying
    # it through add_bookmark.
    rows = list_user_bookmarks_with_tools(db, user_id=user.user_id)
    matched = next((b for b in rows if b[0].tool_slug == payload.tool_slug), None)
    if matched is None:  # pragma: no cover — race / cascade unlikely
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="bookmark_lookup_failed",
        )
    bm_row, tool_row = matched
    return BookmarkedToolCard(
        tool_slug=bm_row.tool_slug,
        bookmarked_at=bm_row.created_at,
        name=tool_row.name,
        category=tool_row.category,
        description=tool_row.description,
        pricing=dict(tool_row.pricing or {}),
        free_tier=bool(tool_row.free_tier),
        score_trust=int(tool_row.score_trust),
        score_productivity=int(tool_row.score_productivity),
        score_ease=int(tool_row.score_ease),
        website_url=tool_row.website_url,
        visibility_tier=tool_row.visibility_tier or "standard",
    )


@router.delete("/{tool_slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bookmark(
    tool_slug: str,
    user: EnsuredCurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Remove a bookmark. Idempotent — 204 whether it existed or not so the
    FE's optimistic-undo flow on SC-014 doesn't surface stale-state errors.
    """
    remove_bookmark(db, user_id=user.user_id, tool_slug=tool_slug)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
