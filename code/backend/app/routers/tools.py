"""/api/tools/{slug} — full tool detail.

Auth-gated (per the SC-008 spec — auth-gated surface). Resolves the
tool's `alternatives` slug list to lite DTOs in a single bulk fetch
(no N+1).

Reviews preview (per the brief's description) is intentionally NOT
embedded here — reviews land in E06-Th01-S01 with their own table and
endpoint. Once that ships, we can either inline the latest 3 in this
DTO or have the FE call /api/reviews?tool_slug= directly. Keeping the
contract narrow now means we won't have to rev when reviews land.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUserDep
from app.db import get_db
from app.repos.tools import get_tool, get_tools_by_slugs
from app.schemas.tool import ToolAlternative, ToolDetail

router = APIRouter(prefix="/api/tools", tags=["tools"])


@router.get("/{slug}", response_model=ToolDetail)
def get_tool_detail(
    slug: str,
    user: CurrentUserDep,  # noqa: ARG001 — gates the route
    db: Annotated[Session, Depends(get_db)],
) -> ToolDetail:
    """Return the full tool DTO. 404 'tool_not_found' on unknown slug."""
    tool = get_tool(db, slug=slug)
    if tool is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="tool_not_found",
        )

    # Resolve alternatives in one query, in the editorial order recorded
    # on the tool itself. Skip slugs that don't resolve (silently — a
    # retracted alternative shouldn't 500 the detail page).
    alt_slugs = list(tool.alternatives or [])
    alt_map = get_tools_by_slugs(db, slugs=alt_slugs)
    alternatives = [ToolAlternative.model_validate(alt_map[s]) for s in alt_slugs if s in alt_map]

    return ToolDetail(
        slug=tool.slug,
        name=tool.name,
        category=tool.category,
        description=tool.description,
        pros=list(tool.pros or []),
        cons=list(tool.cons or []),
        pricing=dict(tool.pricing or {}),
        free_tier=bool(tool.free_tier),
        roles=list(tool.roles or []),
        tasks=list(tool.tasks or []),
        priorities=list(tool.priorities or []),
        score_trust=int(tool.score_trust),
        score_productivity=int(tool.score_productivity),
        score_ease=int(tool.score_ease),
        website_url=tool.website_url,
        visibility_tier=tool.visibility_tier or "standard",
        updated_at=tool.updated_at,
        alternatives=alternatives,
    )
