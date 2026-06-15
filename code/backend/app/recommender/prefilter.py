"""Recommender — candidate pre-filter.

Narrows the catalog to tools worth scoring against this user before the
scoring step runs. The scoring formula is O(catalog × profile-cardinality);
keeping it off tools that have zero hope of ranking is what gets us under
NFR-2 (p95 < 600ms).

## Filter shape

A tool is a candidate if at least ONE of:

  1. `tool.roles && profile.roles_to_match` — array overlap on roles. We
     match against `[profile.role]` plus a small synonym set so e.g. a
     `frontend` profile still picks up `fullstack` tools.
  2. `tool.tasks && profile.tasks` — array overlap on the user's declared
     daily tasks.
  3. `tool.priorities && profile.priorities` — overlap on what the user
     values.

Any one is enough: a tool that doesn't claim a role but matches half the
user's tasks should still be scored. The scoring step then decides whether
it actually clears the spam gate.

## SQL shape

On Postgres, `tool.roles && :user_roles` is the GIN-indexed containment
operator (`text[] && text[]`). The migration in
`20260613_0004_tools_taxonomy_tables.py` declares those GIN indexes. On
SQLite (test path) we don't have GIN or `&&`; the column is JSON-of-list,
so we fall back to a Python-side filter over the full table. This is fine
for tests (small catalogs) and the dialect branch keeps prod fast.

## Public API

  candidates_for(session, profile, *, role=None) -> list[Tool]

Returns the candidate set unsorted. The caller scores + sorts. `role`
overrides the role filter for tests.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tool import Tool

# Role synonym map — fanned in via the BR taxonomy edit if real signal
# emerges. For v1 we hand-write a small table: each key maps to additional
# roles whose tools are also worth surfacing.
_ROLE_SYNONYMS: dict[str, tuple[str, ...]] = {
    "frontend": ("fullstack",),
    "backend": ("fullstack",),
    "fullstack": ("frontend", "backend"),
    "ai_engineer": ("backend", "data_scientist", "ml_researcher"),
    "data_analyst": ("analytics_engineer", "bi_developer"),
    "data_scientist": ("ml_researcher", "ai_engineer", "analytics_engineer"),
    "ml_researcher": ("data_scientist", "ai_engineer"),
    "analytics_engineer": ("data_engineer", "data_analyst"),
    "data_engineer": ("backend", "analytics_engineer"),
    # Founders fan out to early-stage hats they actually wear.
    "ceo": ("founding_pm", "indie_hacker", "ops_founder"),
    "cto": ("founding_engineer", "backend", "fullstack"),
    "founding_engineer": ("backend", "fullstack", "frontend"),
    "founding_pm": ("product_manager", "ceo"),
    "indie_hacker": ("founding_engineer", "ceo"),
}


class _ProfileLike(Protocol):
    """The shape we read from the caller's profile. Subset of the ORM
    `Profile` so tests can pass plain dataclasses or SimpleNamespaces."""

    role: str
    tasks: list[str]
    priorities: list[str]


def _expanded_roles(role: str) -> list[str]:
    """The role we search for, plus synonyms. Skipped for `'other'` —
    free-text picks have no role signal, so we fall back to task/priority
    matches alone."""
    if role == "other" or not role:
        return []
    return [role, *_ROLE_SYNONYMS.get(role, ())]


def _has_overlap(a: Iterable[str] | None, b: Iterable[str] | None) -> bool:
    """In-Python set overlap (used for the SQLite fallback path)."""
    if not a or not b:
        return False
    return bool(set(a) & set(b))


def candidates_for(
    session: Session,
    profile: _ProfileLike,
    *,
    role_override: str | None = None,
) -> list[Tool]:
    """Return the candidate `Tool` rows for this profile. Order undefined.

    Caller is responsible for scoring, sorting, and applying the spam gate.
    """
    role = role_override if role_override is not None else profile.role
    role_keys = _expanded_roles(role)
    tasks = list(profile.tasks or [])
    priorities = list(profile.priorities or [])

    # No signal at all → empty candidate set. Caller surfaces an empty-state.
    if not role_keys and not tasks and not priorities:
        return []

    dialect_name = session.get_bind().dialect.name

    if dialect_name == "postgresql":
        return _postgres_candidates(session, role_keys, tasks, priorities)
    return _python_candidates(session, role_keys, tasks, priorities)


def _postgres_candidates(
    session: Session,
    role_keys: list[str],
    tasks: list[str],
    priorities: list[str],
) -> list[Tool]:
    """ANY-of-three array containment with GIN-indexed `&&`."""
    clauses = []
    if role_keys:
        clauses.append(Tool.roles.op("&&")(role_keys))
    if tasks:
        clauses.append(Tool.tasks.op("&&")(tasks))
    if priorities:
        clauses.append(Tool.priorities.op("&&")(priorities))

    if not clauses:
        return []

    from sqlalchemy import or_

    stmt = select(Tool).where(or_(*clauses))
    return list(session.scalars(stmt))


def _python_candidates(
    session: Session,
    role_keys: list[str],
    tasks: list[str],
    priorities: list[str],
) -> list[Tool]:
    """SQLite (test) fallback — Python-side OR-of-overlaps."""
    rows: list[Tool] = list(session.scalars(select(Tool)))
    out: list[Tool] = []
    for t in rows:
        if (
            _has_overlap(t.roles, role_keys)
            or _has_overlap(t.tasks, tasks)
            or _has_overlap(t.priorities, priorities)
        ):
            out.append(t)
    return out


__all__ = ["candidates_for"]
