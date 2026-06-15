"""'Why this — for YOU' rationale generator.

Deterministic. No LLM. We look at the ScoreBreakdown, find the dimension
that most lifted the score above the others, and produce one sentence
naming the user's task / priority / role overlap with the tool.

Why deterministic instead of LLM-generated:
  * NFR-2 wants p95 < 600ms — an LLM call per card blows that
  * The recommender is the editorial centerpiece; phrasing should be
    consistent, not vibe-y
  * The cache (D-8) holds the rationale alongside the recommendation, so
    every render is the same string a user already saw on a previous load

## Algorithm

1. Identify the dominant signal — the breakdown component whose value is
   highest. We compare *raw component values* (each in 0..1), not their
   weighted contributions, because the user reads the rationale through
   "what about this tool fits me", not "what's the recommender's
   weighting profile".
2. Pull the actual overlapping keys (e.g. which tasks intersect) for
   that dimension and resolve them to taxonomy labels.
3. Render a templated sentence with up to 2 named items + "and N more"
   if there's a longer overlap.

Fallbacks:
  * No overlap on any dimension and only the trust/quality signals
    contributed → render a quality-first sentence ("High trust score and
    great ease of use").
  * Tool has no taxonomy hits AND weak quality → "Worth a look"
    (everything that's still here cleared SPAM_GATE, so we can't
    badmouth).
"""

from __future__ import annotations

from app.recommender.scoring import ScoreBreakdown
from app.taxonomy import get_taxonomy

# Dimension thresholds. A signal "counts" toward the rationale only if it
# crosses the floor — otherwise we'd narrate spurious matches.
_MIN_OVERLAP = 0.10
_MIN_TRUST = 0.70
_MIN_QUALITY = 0.70

# Cap on how many items we name inline before "and N more".
_MAX_NAMED = 2


def _label_lookup(kind: str) -> dict[str, str]:
    tx = get_taxonomy()
    if kind == "task":
        return {t.key: t.label for t in tx.tasks}
    if kind == "priority":
        return {p.key: p.label for p in tx.priorities}
    return {}


def _label_for_role(role_key: str) -> str:
    """Return the taxonomy label for a role; falls back to a humanised slug
    so out-of-taxonomy roles (e.g. legacy data) still read well."""
    tx = get_taxonomy()
    for d in tx.departments:
        for r in d.roles:
            if r.key == role_key:
                return r.label
    return role_key.replace("_", " ").title()


def _natural_join(items: list[str]) -> str:
    """['coding', 'debugging'] -> 'coding and debugging'.
    Three+ uses Oxford comma."""
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def _format_named(labels: list[str]) -> str:
    """Cap at _MAX_NAMED, append 'and N more' if there are more."""
    if len(labels) <= _MAX_NAMED:
        return _natural_join(labels)
    head = labels[:_MAX_NAMED]
    extra = len(labels) - _MAX_NAMED
    suffix = f"{extra} more" if extra > 1 else f"{extra} more"
    return _natural_join(head) + f", and {suffix}"


def _intersect_preserve(profile: list[str], tool: list[str]) -> list[str]:
    """Profile-ordered intersection. Stable so the same {profile, tool}
    pair always renders the same sentence."""
    tool_set = set(tool)
    return [k for k in profile if k in tool_set]


def generate_rationale(
    breakdown: ScoreBreakdown,
    *,
    profile_role: str,
    profile_tasks: list[str],
    profile_priorities: list[str],
    tool_roles: list[str],
    tool_tasks: list[str],
    tool_priorities: list[str],
) -> str:
    """One-sentence personalised explanation. Deterministic."""

    candidates: list[tuple[str, float]] = [
        ("tasks", breakdown.task_overlap),
        ("priorities", breakdown.priority_alignment),
        ("role", breakdown.role_fit if profile_role != "other" else 0.0),
    ]
    candidates.sort(key=lambda x: x[1], reverse=True)
    dominant_kind, dominant_value = candidates[0]

    # Branch by dominant dimension if it's strong enough; otherwise fall back
    # to quality / trust framing.
    if dominant_kind == "tasks" and dominant_value >= _MIN_OVERLAP:
        labels_map = _label_lookup("task")
        overlap = _intersect_preserve(profile_tasks, tool_tasks)
        named = [labels_map.get(k, k.replace("_", " ")) for k in overlap]
        return f"Matches your daily work: {_format_named(named)}."

    if dominant_kind == "priorities" and dominant_value >= _MIN_OVERLAP:
        labels_map = _label_lookup("priority")
        overlap = _intersect_preserve(profile_priorities, tool_priorities)
        named = [labels_map.get(k, k.replace("_", " ")) for k in overlap]
        return f"Aligned with what you value: {_format_named(named)}."

    if dominant_kind == "role" and dominant_value >= 1.0 and profile_role in tool_roles:
        role_label = _label_for_role(profile_role)
        return f"Built for {role_label}s like you."

    # Quality / trust fallbacks — both editorial signals.
    if breakdown.trust_signal >= _MIN_TRUST and breakdown.quality >= _MIN_QUALITY:
        return "High trust score and strong productivity gains."
    if breakdown.trust_signal >= _MIN_TRUST:
        return "One of the most trusted picks in this category."
    if breakdown.quality >= _MIN_QUALITY:
        return "Strong on productivity and ease of use."

    # Final catch-all — anything still here cleared SPAM_GATE.
    return "Worth a look in your stack."


__all__ = ["generate_rationale"]
