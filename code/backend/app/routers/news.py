"""GET /api/news?cursor=&limit= — SC-013 reverse-chron feed.

Auth-gated (Top-bar News link is auth-only per the SC-013 spec).
Cursor-based pagination on (launched_date DESC, id DESC) backed by the
`ix_news_items_launched_date_desc` index from the migration.

`cursor` is the last id of the previous page; the next page returns rows
with `id < cursor`. Cheap, stable, no offset drift on insert.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import CurrentUserDep
from app.db import get_db
from app.repos.news import list_news
from app.schemas.news import NewsItemOut, NewsOut

router = APIRouter(prefix="/api/news", tags=["news"])

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@router.get("", response_model=NewsOut)
def get_news(
    user: CurrentUserDep,  # noqa: ARG001 — gates the route
    db: Annotated[Session, Depends(get_db)],
    cursor: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> NewsOut:
    """Return one page of news items, newest first."""
    rows = list_news(db, limit=limit, before_id=cursor)
    items = [NewsItemOut.model_validate(r) for r in rows]
    # next_cursor is the id of the last item we returned; if we returned
    # fewer than `limit` rows, we're at the tail.
    next_cursor = items[-1].id if len(items) == limit else None
    return NewsOut(items=items, next_cursor=next_cursor)
