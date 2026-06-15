from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class CompareCard(BaseModel):
    """One column of SC-009's comparison table.

    Same fields as the lite tool DTO the FE renders (logo/name come from
    the FE's icon table; we just supply data fields).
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
    score_trust: int
    score_productivity: int
    score_ease: int
    website_url: str
    visibility_tier: str = "standard"


class CompareOut(BaseModel):
    """Order-preserving wire shape. The FE shows columns in slug order."""

    items: list[CompareCard]
    missing: list[str]  # slugs requested that didn't resolve in the catalog
