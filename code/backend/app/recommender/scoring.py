"""Recommender — scoring formula.

A pure function `score_tool(tool, profile) -> ScoreBreakdown`. No DB, no I/O,
no globals. Easy to test, easy to A/B in the future.

## The formula (BR-1 implementation)

We blend five signals into a single 0..1 score:

  score = 0.30 * task_overlap          # how much of the user's day this tool helps with
        + 0.20 * priority_alignment    # does it score on the dimensions the user cares about
        + 0.15 * role_fit              # is it built for this role
        + 0.20 * trust_signal          # do we (editorially) trust it
        + 0.15 * (productivity * 0.6 + ease * 0.4)   # quality blend

Each component is normalised to 0..1:

  * `task_overlap`: Jaccard similarity over the task-key sets, where
    `|profile.tasks ∩ tool.tasks| / |profile.tasks ∪ tool.tasks|`.
    Anchors at 0 when there's zero overlap (so a tool that has nothing to do
    with the user's day starts well below the BR-2 spam gate).
  * `priority_alignment`: same shape over priority keys. Asymmetric tools
    that hit ALL the user's priorities should score higher than ones that
    overlap on a few + claim many irrelevant ones — Jaccard penalises both
    ways, which is what we want.
  * `role_fit`: 1.0 if `profile.role` is in `tool.roles`; 0.5 if the role is
    `"other"` (free-text fallback) or `tool.roles` is empty (uncategorised);
    0.0 otherwise. The pre-filter (T02) will already drop tools that are
    role-incompatible from the candidate set, so role_fit mostly carries
    information for the cases the pre-filter lets through (e.g. "other").
  * `trust_signal`: `tool.score_trust / 100`. Editorial.
  * `quality blend`: a 60/40 weighted mean of `score_productivity` and
    `score_ease`. 60/40 because spec calls trust/productivity/ease a
    triple but our v1 audience cares more about "does it actually save me
    time" than "is it nice to use".

The weights sum to 1.0; the result is always in [0, 1].

The BR-2 spam gate (drop tools whose score is < 0.15) is enforced in the
caller (T05 — the API endpoint), not here. This keeps the scoring function
pure and the gate testable independently.

The function returns a `ScoreBreakdown` dataclass (not a bare float) so the
"Why this?" rationale generator (T06) can pull the components out without
re-running the math.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@runtime_checkable
class ToolLike(Protocol):
    """Minimal Tool surface the scorer touches.

    Defined as a protocol so tests don't need real ORM rows and so the
    scorer never accidentally reaches for DB-bound state (lazy attrs etc.).
    """

    slug: str
    roles: list[str]
    tasks: list[str]
    priorities: list[str]
    score_trust: int
    score_productivity: int
    score_ease: int


@runtime_checkable
class ProfileLike(Protocol):
    role: str
    tasks: list[str]
    priorities: list[str]


@dataclass(frozen=True, slots=True)
class ScoreBreakdown:
    """Per-tool score plus the components that produced it."""

    score: float
    task_overlap: float
    priority_alignment: float
    role_fit: float
    trust_signal: float
    quality: float


# Weights — see module docstring. Sum must be 1.0.
W_TASK_OVERLAP = 0.30
W_PRIORITY_ALIGNMENT = 0.20
W_ROLE_FIT = 0.15
W_TRUST = 0.20
W_QUALITY = 0.15

W_QUALITY_PRODUCTIVITY = 0.60
W_QUALITY_EASE = 0.40

# Public so callers (and tests) can import the spam gate threshold.
SPAM_GATE = 0.15

ROLE_OTHER = "other"


def _jaccard(a: list[str], b: list[str]) -> float:
    """Jaccard similarity over set views of two lists.

    Returns 0.0 when both sides are empty (no signal — neither side asserts
    anything). The convention for `Jaccard(∅, ∅)` is sometimes 1.0; we pick
    0.0 so a profile with no tasks declared can't accidentally rank junk.
    """
    sa = set(a)
    sb = set(b)
    if not sa and not sb:
        return 0.0
    intersection = sa & sb
    union = sa | sb
    return len(intersection) / len(union) if union else 0.0


def _role_fit(*, profile_role: str, tool_roles: list[str]) -> float:
    """1.0 if the user's role is explicitly listed; 0.5 for fuzzy cases;
    0.0 for explicit miss. See module docstring for the rationale."""
    if profile_role == ROLE_OTHER:
        return 0.5
    if not tool_roles:
        return 0.5
    return 1.0 if profile_role in tool_roles else 0.0


def _quality(productivity: int, ease: int) -> float:
    productivity = max(0, min(100, productivity))
    ease = max(0, min(100, ease))
    return (productivity * W_QUALITY_PRODUCTIVITY + ease * W_QUALITY_EASE) / 100.0


def _trust_signal(score_trust: int) -> float:
    return max(0, min(100, score_trust)) / 100.0


def score_tool(tool: ToolLike, profile: ProfileLike) -> ScoreBreakdown:
    """Score a single tool against a profile. Pure. Returns 0..1.

    See module docstring for the full formula. This is the only place the
    weights live — callers compose this into list-level operations
    (filter, dedupe, sort) one layer up.
    """
    task_overlap = _jaccard(tool.tasks, profile.tasks)
    priority_alignment = _jaccard(tool.priorities, profile.priorities)
    role_fit = _role_fit(profile_role=profile.role, tool_roles=list(tool.roles))
    trust_signal = _trust_signal(tool.score_trust)
    quality = _quality(tool.score_productivity, tool.score_ease)

    score = (
        W_TASK_OVERLAP * task_overlap
        + W_PRIORITY_ALIGNMENT * priority_alignment
        + W_ROLE_FIT * role_fit
        + W_TRUST * trust_signal
        + W_QUALITY * quality
    )
    # Clamp to handle any float-arithmetic edges (shouldn't fire in practice).
    score = max(0.0, min(1.0, score))

    return ScoreBreakdown(
        score=score,
        task_overlap=task_overlap,
        priority_alignment=priority_alignment,
        role_fit=role_fit,
        trust_signal=trust_signal,
        quality=quality,
    )


__all__ = [
    "SPAM_GATE",
    "ScoreBreakdown",
    "score_tool",
]
