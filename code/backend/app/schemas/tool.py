from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ToolAlternative(BaseModel):
    """Lite shape used inside ToolDetail.alternatives — just enough to
    render an alt-card without re-fetching."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    category: str
    score_trust: int
    score_productivity: int
    score_ease: int
    visibility_tier: str = "standard"


class ToolDetail(BaseModel):
    """Full DTO returned by GET /api/tools/{slug}.

    Covers the SC-008 binds: name, category, description, 3 score bars,
    pros/cons, pricing, "Best for" tags (roles/tasks/priorities), Overhyped
    badge (visibility_tier), alternatives.
    """

    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    category: str
    description: str

    pros: list[str]
    cons: list[str]
    pricing: dict[str, Any]
    free_tier: bool

    roles: list[str]
    tasks: list[str]
    priorities: list[str]

    score_trust: int
    score_productivity: int
    score_ease: int

    website_url: str
    visibility_tier: str = "standard"
    updated_at: datetime

    alternatives: list[ToolAlternative]
