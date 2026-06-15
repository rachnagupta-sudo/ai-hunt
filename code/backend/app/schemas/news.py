from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class NewsItemOut(BaseModel):
    """One row in SC-013's reverse-chron feed."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    summary: str
    launched_date: date
    source_url: str
    useful_label: str
    tool_slug: str | None = None
    created_at: datetime


class NewsOut(BaseModel):
    """Cursor-paginated response.

    `next_cursor` is the id to pass back as `?cursor=` for the next page;
    null means there are no more rows. Keeping the cursor as an opaque-ish
    integer (rather than a base64-encoded blob) is fine because rows in
    `news_items` are immutable from the FE's perspective.
    """

    items: list[NewsItemOut]
    next_cursor: int | None = None
