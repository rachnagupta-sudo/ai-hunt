"""Recommender pipeline — composes prefilter → score → spam-gate → sort → variety.

Pure-ish orchestration that the API endpoint (T05) and the cache wrapper
call into. The pieces (prefilter, scoring, variety) live in their own
modules; this is the glue.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from sqlalchemy.orm import Session

from app.models.tool import Tool
from app.recommender.prefilter import candidates_for
from app.recommender.scoring import SPAM_GATE, ScoreBreakdown, score_tool
from app.recommender.variety import VarietySplit, apply_variety


@dataclass(frozen=True, slots=True)
class ScoredTool:
    tool: Tool
    breakdown: ScoreBreakdown

    @property
    def category(self) -> str:
        # Surface .category at this level so apply_variety can dedupe by it
        # without the variety module needing to know about Tool.
        return self.tool.category


@dataclass(frozen=True, slots=True)
class Recommendations:
    """Pipeline output. `top` is the dashboard above-the-fold (≤ limit
    items, BR-7 deduped); `rest` is "More worth considering"."""

    top: list[ScoredTool]
    rest: list[ScoredTool]


@runtime_checkable
class ProfileLike(Protocol):
    """Structural subset of `Profile` the recommender reads."""

    role: str
    tasks: list[str]
    priorities: list[str]


def compute_recommendations(
    session: Session,
    profile: ProfileLike,
    *,
    limit: int = 6,
) -> Recommendations:
    """End-to-end: candidates → scored → above-spam-gate → sorted desc → variety.

    Pure compute: no cache, no I/O beyond the DB read. The API endpoint
    wraps this with the per-user cache (D-8).
    """
    candidates = candidates_for(session, profile)
    scored = [ScoredTool(tool=t, breakdown=score_tool(t, profile)) for t in candidates]
    # BR-2 spam gate.
    survivors = [s for s in scored if s.breakdown.score >= SPAM_GATE]
    survivors.sort(key=lambda s: s.breakdown.score, reverse=True)

    split: VarietySplit[ScoredTool] = apply_variety(survivors, top_n=limit)
    return Recommendations(top=split.top, rest=split.rest)


__all__ = ["Recommendations", "ScoredTool", "compute_recommendations"]
