"""GET /api/recommendations?limit=N — the SC-007 dashboard payload.

Per-user cache (D-8, TTL 5min) → pipeline (prefilter → score → spam gate
→ variety dedupe) → DTO. Auth-gated. The cache key is namespaced by
limit so different `?limit=` queries don't collide.

The cache wrapper (app.core.cache) silently downgrades to a no-op
in-memory backend in dev/test, so this endpoint works end-to-end without
Upstash provisioned.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUserDep
from app.core.cache import get_cache, recommendation_key_for_limit
from app.core.logging import get_logger
from app.db import get_db
from app.models.profile import Profile
from app.recommender.pipeline import (
    Recommendations,
    ScoredTool,
    compute_recommendations,
)
from app.recommender.rationale import generate_rationale
from app.repos.profiles import get_profile
from app.schemas.recommendation import RecommendationCard, RecommendationsOut

log = get_logger("app.recommendations")

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])

CACHE_TTL_SECONDS = 300  # D-8: 5 minutes
DEFAULT_LIMIT = 6
MAX_LIMIT = 24


def _scored_to_card(s: ScoredTool, profile: Profile) -> RecommendationCard:
    t = s.tool
    why = generate_rationale(
        s.breakdown,
        profile_role=profile.role,
        profile_tasks=list(profile.tasks),
        profile_priorities=list(profile.priorities),
        tool_roles=list(t.roles),
        tool_tasks=list(t.tasks),
        tool_priorities=list(t.priorities),
    )
    return RecommendationCard(
        slug=t.slug,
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
        score=round(s.breakdown.score, 4),
        why_for_you=why,
    )


def _to_dto(recs: Recommendations, profile: Profile) -> RecommendationsOut:
    return RecommendationsOut(
        top=[_scored_to_card(s, profile) for s in recs.top],
        rest=[_scored_to_card(s, profile) for s in recs.rest],
        cached=False,
    )


def _cache_key(user_id: str, limit: int) -> str:
    # Single source of truth lives in app.core.cache; importing it here
    # keeps the route + the invalidator (E02-Th03-S01-T05) in lockstep.
    return recommendation_key_for_limit(user_id, limit)


@router.get("", response_model=RecommendationsOut)
def get_recommendations(
    user: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
) -> RecommendationsOut:
    """Return the caller's personalised top tools.

    404 'profile_not_found' when the user hasn't completed onboarding —
    matches the GET /api/profiles/me convention so the FE can branch on a
    single signal.
    """
    profile = get_profile(db, user_id=user.user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="profile_not_found",
        )

    cache = get_cache()
    key = _cache_key(user.user_id, limit)

    cached = cache.get_json(key)
    if cached is not None:
        log.info("recommendations.cache_hit", user_id=user.user_id, limit=limit)
        # Mark `cached: true` on the way out so the FE / observability can
        # tell warm vs cold without changing the contract.
        try:
            dto = RecommendationsOut.model_validate(cached)
            return dto.model_copy(update={"cached": True})
        except Exception as exc:  # noqa: BLE001
            # Cache corruption — log + recompute. Never fail the request.
            log.warning(
                "recommendations.cache_decode_failed",
                user_id=user.user_id,
                error=str(exc),
            )

    log.info("recommendations.compute", user_id=user.user_id, limit=limit)
    recs = compute_recommendations(db, profile, limit=limit)
    dto = _to_dto(recs, profile)

    cache.set_json(key, dto.model_dump(mode="json"), ttl=CACHE_TTL_SECONDS)
    return dto
