"""Tools repository — DB ops on the `tools` table."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tool import Tool


def get_tool(session: Session, *, slug: str) -> Tool | None:
    return session.get(Tool, slug)


def get_tools_by_slugs(session: Session, *, slugs: list[str]) -> dict[str, Tool]:
    """Bulk-fetch tools by slug. Used by /api/tools/{slug} to resolve the
    `alternatives` slug list to a list of small DTOs without N+1.

    Returns a dict keyed by slug for cheap reordering at the call site.
    """
    if not slugs:
        return {}
    stmt = select(Tool).where(Tool.slug.in_(slugs))
    return {t.slug: t for t in session.scalars(stmt)}


def upsert_tool(
    session: Session,
    *,
    slug: str,
    name: str,
    category: str,
    description: str,
    pros: list[str],
    cons: list[str],
    pricing: dict[str, Any],
    free_tier: bool,
    roles: list[str],
    tasks: list[str],
    priorities: list[str],
    score_trust: int,
    score_productivity: int,
    score_ease: int,
    alternatives: list[str],
    website_url: str,
    visibility_tier: str,
) -> Tool:
    """Insert-or-update by slug. Used by the seed loader.

    Existing rows have ALL editorial fields refreshed — `tools.json` is
    the source of truth. The caller commits.
    """
    existing = session.get(Tool, slug)
    if existing is None:
        existing = Tool(
            slug=slug,
            name=name,
            category=category,
            description=description,
            pros=list(pros),
            cons=list(cons),
            pricing=dict(pricing),
            free_tier=free_tier,
            roles=list(roles),
            tasks=list(tasks),
            priorities=list(priorities),
            score_trust=score_trust,
            score_productivity=score_productivity,
            score_ease=score_ease,
            alternatives=list(alternatives),
            website_url=website_url,
            visibility_tier=visibility_tier,
        )
        session.add(existing)
    else:
        existing.name = name
        existing.category = category
        existing.description = description
        existing.pros = list(pros)
        existing.cons = list(cons)
        existing.pricing = dict(pricing)
        existing.free_tier = free_tier
        existing.roles = list(roles)
        existing.tasks = list(tasks)
        existing.priorities = list(priorities)
        existing.score_trust = score_trust
        existing.score_productivity = score_productivity
        existing.score_ease = score_ease
        existing.alternatives = list(alternatives)
        existing.website_url = website_url
        existing.visibility_tier = visibility_tier
    session.flush()
    return existing


__all__ = ["get_tool", "get_tools_by_slugs", "upsert_tool"]
