"""Tests for the pure scoring function — the BR-1 implementation.

The function is intentionally a function (no DB), so we use small dataclass
fakes instead of ORM rows.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from app.recommender.scoring import (
    SPAM_GATE,
    ScoreBreakdown,
    score_tool,
)


@dataclass
class FakeTool:
    slug: str = "t"
    roles: list[str] = field(default_factory=list)
    tasks: list[str] = field(default_factory=list)
    priorities: list[str] = field(default_factory=list)
    score_trust: int = 50
    score_productivity: int = 50
    score_ease: int = 50


@dataclass
class FakeProfile:
    role: str = "backend"
    tasks: list[str] = field(default_factory=list)
    priorities: list[str] = field(default_factory=list)


def _ideal_pair() -> tuple[FakeTool, FakeProfile]:
    """Tool that fits perfectly: same tasks, same priorities, role match,
    100/100/100 editorial scores."""
    profile = FakeProfile(
        role="backend",
        tasks=["coding", "debugging", "code_review"],
        priorities=["save_time", "automation"],
    )
    tool = FakeTool(
        slug="cursor",
        roles=["backend", "frontend"],
        tasks=["coding", "debugging", "code_review"],
        priorities=["save_time", "automation"],
        score_trust=100,
        score_productivity=100,
        score_ease=100,
    )
    return tool, profile


def test_score_in_unit_interval() -> None:
    tool, profile = _ideal_pair()
    s = score_tool(tool, profile)
    assert 0.0 <= s.score <= 1.0


def test_perfect_fit_scores_one() -> None:
    """The maximum-possible inputs should produce 1.0 (subject to float ε)."""
    tool, profile = _ideal_pair()
    s = score_tool(tool, profile)
    assert s.score == pytest.approx(1.0)
    # And every component is at its ceiling.
    assert s.task_overlap == 1.0
    assert s.priority_alignment == 1.0
    assert s.role_fit == 1.0
    assert s.trust_signal == 1.0
    assert s.quality == 1.0


def test_returns_breakdown() -> None:
    tool, profile = _ideal_pair()
    s = score_tool(tool, profile)
    assert isinstance(s, ScoreBreakdown)


def test_unrelated_tool_below_spam_gate() -> None:
    """A tool with no overlap on tasks/priorities/role and weak editorial
    scores must score below the BR-2 spam gate (0.15)."""
    profile = FakeProfile(
        role="backend",
        tasks=["coding", "debugging"],
        priorities=["save_time"],
    )
    spam = FakeTool(
        slug="spam",
        roles=["sales_manager"],
        tasks=["call_summaries", "scheduling"],
        priorities=["team_collaboration"],
        score_trust=10,
        score_productivity=10,
        score_ease=10,
    )
    s = score_tool(spam, profile)
    assert s.score < SPAM_GATE


def test_role_other_gets_partial_role_fit() -> None:
    """When the user picked 'other' on SC-004 free-text, we don't know which
    tools fit. role_fit drops to 0.5 so they still get scored, just below
    perfect."""
    profile = FakeProfile(
        role="other",
        tasks=["coding"],
        priorities=["save_time"],
    )
    tool = FakeTool(
        slug="t",
        roles=["backend"],
        tasks=["coding"],
        priorities=["save_time"],
        score_trust=100,
        score_productivity=100,
        score_ease=100,
    )
    s = score_tool(tool, profile)
    assert s.role_fit == 0.5


def test_role_mismatch_zeroes_role_fit() -> None:
    profile = FakeProfile(role="backend", tasks=["coding"], priorities=["save_time"])
    tool = FakeTool(
        slug="t",
        roles=["sales_manager"],
        tasks=["coding"],
        priorities=["save_time"],
        score_trust=100,
        score_productivity=100,
        score_ease=100,
    )
    s = score_tool(tool, profile)
    assert s.role_fit == 0.0


def test_empty_tool_roles_treated_as_fuzzy() -> None:
    """Uncategorised tool (no roles listed) → 0.5 role_fit so it can still
    surface for any role rather than scoring 0 by default."""
    profile = FakeProfile(role="backend", tasks=["coding"], priorities=["save_time"])
    tool = FakeTool(
        slug="t",
        roles=[],
        tasks=["coding"],
        priorities=["save_time"],
        score_trust=100,
        score_productivity=100,
        score_ease=100,
    )
    s = score_tool(tool, profile)
    assert s.role_fit == 0.5


def test_jaccard_partial_overlap() -> None:
    """Tasks overlap 1 of 3 → Jaccard = 1/5 = 0.2."""
    profile = FakeProfile(role="backend", tasks=["a", "b", "c"], priorities=["x"])
    tool = FakeTool(
        slug="t",
        roles=["backend"],
        tasks=["a", "d", "e"],
        priorities=["x"],
        score_trust=0,
        score_productivity=0,
        score_ease=0,
    )
    s = score_tool(tool, profile)
    assert s.task_overlap == pytest.approx(1 / 5)


def test_empty_user_lists_score_zero_overlap() -> None:
    """If the user declared no tasks, we don't reward anything for matching
    nothing — task_overlap stays at 0."""
    profile = FakeProfile(role="backend", tasks=[], priorities=[])
    tool = FakeTool(
        slug="t",
        roles=["backend"],
        tasks=["coding"],
        priorities=["save_time"],
        score_trust=80,
        score_productivity=80,
        score_ease=80,
    )
    s = score_tool(tool, profile)
    assert s.task_overlap == 0.0
    assert s.priority_alignment == 0.0


def test_clamps_out_of_range_editorial_scores() -> None:
    """Editorial scores are 0..100 by spec but we defensive-clamp anyway."""
    profile = FakeProfile(role="backend", tasks=["coding"], priorities=["save_time"])
    tool = FakeTool(
        slug="t",
        roles=["backend"],
        tasks=["coding"],
        priorities=["save_time"],
        score_trust=200,
        score_productivity=-50,
        score_ease=150,
    )
    s = score_tool(tool, profile)
    assert s.trust_signal == 1.0
    # productivity clamped to 0, ease clamped to 100 → quality = 0*.6 + 1*.4
    assert s.quality == pytest.approx(0.4)


def test_better_match_outranks_worse_match() -> None:
    """Sanity: more overlap should produce a strictly higher score, all else equal."""
    profile = FakeProfile(
        role="backend",
        tasks=["a", "b", "c", "d"],
        priorities=["x", "y"],
    )
    high = FakeTool(
        slug="hi",
        roles=["backend"],
        tasks=["a", "b", "c", "d"],
        priorities=["x", "y"],
        score_trust=70,
        score_productivity=70,
        score_ease=70,
    )
    low = FakeTool(
        slug="lo",
        roles=["backend"],
        tasks=["a"],
        priorities=["x"],
        score_trust=70,
        score_productivity=70,
        score_ease=70,
    )
    assert score_tool(high, profile).score > score_tool(low, profile).score


def test_pure_function_no_side_effects() -> None:
    """The function must not mutate either argument — important since the
    caller will reuse the same profile across many tools."""
    profile = FakeProfile(role="backend", tasks=["coding"], priorities=["save_time"])
    profile_tasks_before = list(profile.tasks)
    profile_priorities_before = list(profile.priorities)

    tool = FakeTool(
        slug="t",
        roles=["backend"],
        tasks=["coding"],
        priorities=["save_time"],
        score_trust=80,
        score_productivity=80,
        score_ease=80,
    )
    tool_tasks_before = list(tool.tasks)
    tool_priorities_before = list(tool.priorities)

    score_tool(tool, profile)

    assert profile.tasks == profile_tasks_before
    assert profile.priorities == profile_priorities_before
    assert tool.tasks == tool_tasks_before
    assert tool.priorities == tool_priorities_before


def test_weights_sum_to_one() -> None:
    """If anyone tweaks weights, the score must remain in [0,1]."""
    from app.recommender.scoring import (
        W_PRIORITY_ALIGNMENT,
        W_QUALITY,
        W_ROLE_FIT,
        W_TASK_OVERLAP,
        W_TRUST,
    )

    total = W_TASK_OVERLAP + W_PRIORITY_ALIGNMENT + W_ROLE_FIT + W_TRUST + W_QUALITY
    assert total == pytest.approx(1.0)
