from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

# BR-9 + SC-016
MIN_TEXT_CHARS = 20
MAX_TEXT_CHARS = 500
MIN_STARS = 1
MAX_STARS = 5
MAX_PRODUCTIVITY_HOURS = 168  # one week — anything more is a typo


class ReviewIn(BaseModel):
    """POST /api/reviews body. user_id always comes from the JWT, never
    from the request, so we don't accept it here."""

    tool_slug: str = Field(min_length=1, max_length=64)
    stars: int = Field(ge=MIN_STARS, le=MAX_STARS)
    text: str = Field(min_length=MIN_TEXT_CHARS, max_length=MAX_TEXT_CHARS)
    productivity_gain_hours: int | None = Field(
        default=None,
        ge=0,
        le=MAX_PRODUCTIVITY_HOURS,
    )

    @field_validator("text")
    @classmethod
    def _strip_check(cls, v: str) -> str:
        # BR-9 says >=20 chars of *content*, so reject 20 spaces.
        if len(v.strip()) < MIN_TEXT_CHARS:
            raise ValueError(f"text must be at least {MIN_TEXT_CHARS} non-whitespace chars")
        return v


class ReviewOut(BaseModel):
    """List item shape for SC-008's reviews tab."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: str
    tool_slug: str
    stars: int
    text: str
    productivity_gain_hours: int | None
    created_at: datetime


class ReviewsOut(BaseModel):
    items: list[ReviewOut]
    count: int
