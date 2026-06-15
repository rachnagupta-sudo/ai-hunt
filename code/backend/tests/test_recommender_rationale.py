"""Tests for the deterministic rationale generator."""

from __future__ import annotations

from app.recommender.rationale import generate_rationale
from app.recommender.scoring import score_tool


# Use a tiny fake-row helper that satisfies the scoring Protocol.
class _Row:
    def __init__(
        self,
        *,
        role: str = "backend",
        tasks: list[str] | None = None,
        priorities: list[str] | None = None,
        roles: list[str] | None = None,
        score_trust: int = 50,
        score_productivity: int = 50,
        score_ease: int = 50,
    ) -> None:
        self.slug = "t"
        self.role = role
        self.roles = roles or []
        self.tasks = tasks or []
        self.priorities = priorities or []
        self.score_trust = score_trust
        self.score_productivity = score_productivity
        self.score_ease = score_ease


def _make_breakdown(profile: _Row, tool: _Row) -> object:
    return score_tool(tool, profile)


def test_task_overlap_dominant_yields_daily_work_phrase() -> None:
    profile = _Row(
        tasks=["coding", "debugging", "code_review"],
        priorities=[],
        role="backend",
    )
    tool = _Row(
        tasks=["coding", "debugging"],
        priorities=[],
        roles=[],
        score_trust=50,
        score_productivity=50,
        score_ease=50,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert text.startswith("Matches your daily work:")
    # Lookups resolve to taxonomy labels.
    assert "Coding" in text
    assert "Debugging" in text


def test_priority_overlap_dominant_yields_aligned_phrase() -> None:
    profile = _Row(
        tasks=[],
        priorities=["save_time", "automation"],
        role="other",  # zero out role contribution to ensure priorities dominate
    )
    tool = _Row(
        tasks=[],
        priorities=["save_time", "automation"],
        roles=[],
        score_trust=10,
        score_productivity=10,
        score_ease=10,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert text.startswith("Aligned with what you value:")
    assert "Save time" in text
    assert "Automation" in text


def test_role_dominant_yields_built_for_phrase() -> None:
    """No tasks/priorities given; explicit role match => role fit dominates."""
    profile = _Row(role="backend", tasks=[], priorities=[])
    tool = _Row(role="backend", roles=["backend"], tasks=[], priorities=[])
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role="backend",
        profile_tasks=[],
        profile_priorities=[],
        tool_roles=["backend"],
        tool_tasks=[],
        tool_priorities=[],
    )
    assert text == "Built for Backend Engineers like you."


def test_named_items_capped_to_two_with_more() -> None:
    profile = _Row(
        tasks=["coding", "debugging", "code_review", "writing_tests"],
        priorities=[],
        role="other",
    )
    tool = _Row(
        tasks=["coding", "debugging", "code_review", "writing_tests"],
        priorities=[],
        roles=[],
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    # 4 overlap → "Coding, Debugging, and 2 more"
    assert "and 2 more" in text


def test_quality_and_trust_fallback() -> None:
    """No overlap signals; tool is editorially excellent."""
    profile = _Row(role="other", tasks=[], priorities=[])
    tool = _Row(
        role="backend",
        roles=[],
        tasks=[],
        priorities=[],
        score_trust=95,
        score_productivity=95,
        score_ease=80,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert text == "High trust score and strong productivity gains."


def test_trust_only_fallback() -> None:
    profile = _Row(role="other", tasks=[], priorities=[])
    tool = _Row(
        roles=[],
        tasks=[],
        priorities=[],
        score_trust=90,
        score_productivity=10,
        score_ease=10,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert text == "One of the most trusted picks in this category."


def test_quality_only_fallback() -> None:
    profile = _Row(role="other", tasks=[], priorities=[])
    tool = _Row(
        roles=[],
        tasks=[],
        priorities=[],
        score_trust=10,
        score_productivity=90,
        score_ease=90,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert text == "Strong on productivity and ease of use."


def test_final_catch_all() -> None:
    """Nothing aligns; cleared SPAM_GATE only by lucky priority hit etc."""
    profile = _Row(role="other", tasks=[], priorities=[])
    tool = _Row(
        roles=[],
        tasks=[],
        priorities=[],
        score_trust=10,
        score_productivity=10,
        score_ease=10,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert text == "Worth a look in your stack."


def test_deterministic_same_inputs_same_output() -> None:
    """Same {profile, tool} must produce the same string. Used by the cache
    layer (the rationale is captured in the cached payload)."""
    profile = _Row(
        role="backend",
        tasks=["coding", "debugging"],
        priorities=["save_time"],
    )
    tool = _Row(
        roles=["backend"],
        tasks=["coding", "debugging"],
        priorities=["save_time"],
        score_trust=80,
        score_productivity=80,
        score_ease=80,
    )
    bd1 = _make_breakdown(profile, tool)
    bd2 = _make_breakdown(profile, tool)
    a = generate_rationale(
        bd1,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    b = generate_rationale(
        bd2,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert a == b


def test_role_other_does_not_trigger_built_for() -> None:
    """When profile.role is 'other' (free-text from SC-004), we don't claim
    a role-fit rationale even if the breakdown's role_fit is non-zero.

    We forge a breakdown directly rather than scoring fakes so the role_fit
    component carries the 0.5 fuzzy value the scorer would emit.
    """
    from app.recommender.scoring import ScoreBreakdown

    forged = ScoreBreakdown(
        score=0.075,
        task_overlap=0.0,
        priority_alignment=0.0,
        role_fit=0.5,  # fuzzy due to role='other'
        trust_signal=0.10,
        quality=0.10,
    )
    text = generate_rationale(
        forged,
        profile_role="other",
        profile_tasks=[],
        profile_priorities=[],
        tool_roles=[],
        tool_tasks=[],
        tool_priorities=[],
    )
    assert "Built for" not in text


def test_unknown_keys_get_humanised_fallback() -> None:
    """Defensive: tool has tasks not in the taxonomy → humanise the slug."""
    profile = _Row(role="other", tasks=["custom_task"], priorities=[])
    tool = _Row(
        roles=[],
        tasks=["custom_task"],
        priorities=[],
        score_trust=10,
        score_productivity=10,
        score_ease=10,
    )
    bd = _make_breakdown(profile, tool)
    text = generate_rationale(
        bd,
        profile_role=profile.role,
        profile_tasks=profile.tasks,
        profile_priorities=profile.priorities,
        tool_roles=tool.roles,
        tool_tasks=tool.tasks,
        tool_priorities=tool.priorities,
    )
    assert "custom task" in text  # underscore → space, not raised
