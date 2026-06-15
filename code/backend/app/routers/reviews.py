"""/api/reviews — POST a review, GET visible list per tool.

Auth-scoped: user_id always comes from the JWT, never from the request.
SC-008 reviews tab + SC-016 add-review modal bind here.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import EnsuredCurrentUserDep
from app.db import get_db
from app.moderation import contains_banned_word
from app.repos.bookmarks import tool_exists
from app.repos.reviews import add_review, list_visible_for_tool
from app.schemas.review import ReviewIn, ReviewOut, ReviewsOut

router = APIRouter(prefix="/api/reviews", tags=["reviews"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@router.get("", response_model=ReviewsOut)
def list_reviews(
    db: Annotated[Session, Depends(get_db)],
    tool_slug: Annotated[str, Query(min_length=1, max_length=64)],
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ReviewsOut:
    """Visible reviews for a tool, newest first.

    Public — SC-008 is auth-gated at the route level (FE redirects), but
    the data itself is editorial / community content so we don't gate the
    JSON. (Hidden=true rows are filtered server-side.)
    """
    rows = list_visible_for_tool(db, tool_slug=tool_slug, limit=limit, offset=offset)
    items = [ReviewOut.model_validate(r) for r in rows]
    return ReviewsOut(items=items, count=len(items))


@router.post(
    "",
    response_model=ReviewOut,
    status_code=status.HTTP_201_CREATED,
)
def post_review(
    payload: ReviewIn,
    user: EnsuredCurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> ReviewOut:
    """Post a review.

    Validation chain:
      1. Pydantic enforces stars 1..5, text 20..500 chars, productivity gain
         non-negative + <=168h.
      2. Banned-word filter (BR-9) — case-insensitive, whole-word match.
         Rejected with 422 'banned_word_in_review' so the FE can show the
         exact toast SC-016 specifies for the error state.
      3. Tool slug must resolve — 404 'tool_not_found' otherwise.

    Uses EnsuredCurrentUserDep so a brand-new Clerk user can leave their
    first review before the user.created webhook fires (FK-safe).
    """
    if contains_banned_word(payload.text):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="banned_word_in_review",
        )

    if not tool_exists(db, tool_slug=payload.tool_slug):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="tool_not_found",
        )

    row = add_review(
        db,
        user_id=user.user_id,
        tool_slug=payload.tool_slug,
        stars=payload.stars,
        text=payload.text,
        productivity_gain_hours=payload.productivity_gain_hours,
    )
    db.commit()
    db.refresh(row)
    return ReviewOut.model_validate(row)
