from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BookmarkIn(BaseModel):
    """POST /api/bookmarks body — just the slug. user_id comes from the JWT."""

    tool_slug: str = Field(min_length=1, max_length=64)


class BookmarkedToolCard(BaseModel):
    """List item shape for GET /api/bookmarks. Mirrors RecommendationCard's
    fields the FE actually renders on SC-014, plus bookmark metadata."""

    model_config = ConfigDict(from_attributes=True)

    # Bookmark side
    tool_slug: str
    bookmarked_at: datetime

    # Tool side
    name: str
    category: str
    description: str
    pricing: dict[str, Any]
    free_tier: bool
    score_trust: int
    score_productivity: int
    score_ease: int
    website_url: str
    visibility_tier: str = "standard"


class BookmarksOut(BaseModel):
    items: list[BookmarkedToolCard]
    count: int
