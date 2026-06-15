from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class RecommendationCard(BaseModel):
    """One tool card on the dashboard. Shape matches SC-007's bind points."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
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

    # Personalised fields.
    score: float
    why_for_you: str | None = None


class RecommendationsOut(BaseModel):
    """Pipeline output, FE-shaped."""

    top: list[RecommendationCard]
    rest: list[RecommendationCard]
    cached: bool = False
