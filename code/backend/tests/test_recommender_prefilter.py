"""Tests for the candidate pre-filter.

Use the SQLite fallback path — same OR-of-three logic as Postgres, but
runs in-memory so the test is hermetic. The Postgres array-overlap path is
covered by inspection: the migration declares the GIN indexes and the SQL
literally says `&&`, which Postgres parses as `arrayoverlap`.
"""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models.tool import Tool
from app.recommender.prefilter import candidates_for


@pytest.fixture()
def session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SL = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    s = SL()
    try:
        yield s
    finally:
        s.close()
        engine.dispose()


@dataclass
class FakeProfile:
    role: str = "backend"
    tasks: list[str] = field(default_factory=list)
    priorities: list[str] = field(default_factory=list)


def _add_tool(s: Session, **kwargs: object) -> None:
    defaults: dict[str, object] = {
        "name": "T",
        "category": "ide",
        "description": "",
        "pros": [],
        "cons": [],
        "pricing": {},
        "free_tier": False,
        "roles": [],
        "tasks": [],
        "priorities": [],
        "score_trust": 0,
        "score_productivity": 0,
        "score_ease": 0,
        "alternatives": [],
        "website_url": "",
    }
    defaults.update(kwargs)
    s.add(Tool(**defaults))  # type: ignore[arg-type]


def test_role_match_is_a_candidate(session: Session) -> None:
    _add_tool(session, slug="cursor", roles=["backend"])
    session.commit()

    rows = candidates_for(session, FakeProfile(role="backend"))
    assert {r.slug for r in rows} == {"cursor"}


def test_task_match_alone_is_enough(session: Session) -> None:
    _add_tool(session, slug="grammarly", roles=["marketer"], tasks=["copywriting"])
    session.commit()

    profile = FakeProfile(role="backend", tasks=["copywriting"])
    rows = candidates_for(session, profile)
    assert {r.slug for r in rows} == {"grammarly"}


def test_priority_match_alone_is_enough(session: Session) -> None:
    _add_tool(session, slug="t", roles=["sales"], priorities=["save_time"])
    session.commit()

    profile = FakeProfile(role="backend", priorities=["save_time"])
    rows = candidates_for(session, profile)
    assert {r.slug for r in rows} == {"t"}


def test_no_signal_returns_no_candidates(session: Session) -> None:
    _add_tool(session, slug="t", roles=["backend"])
    session.commit()

    rows = candidates_for(session, FakeProfile(role="other", tasks=[], priorities=[]))
    assert rows == []


def test_role_other_does_not_match_on_role(session: Session) -> None:
    """role=other has no role signal; only task/priority overlap matters."""
    _add_tool(session, slug="t1", roles=["frontend"])
    _add_tool(session, slug="t2", roles=["frontend"], tasks=["coding"])
    session.commit()

    profile = FakeProfile(role="other", tasks=["coding"], priorities=[])
    rows = {r.slug for r in candidates_for(session, profile)}
    assert rows == {"t2"}  # role-only match excluded


def test_synonym_expansion_includes_fullstack_for_backend(session: Session) -> None:
    _add_tool(session, slug="cursor", roles=["fullstack"])
    session.commit()

    rows = candidates_for(session, FakeProfile(role="backend"))
    assert {r.slug for r in rows} == {"cursor"}


def test_unrelated_tool_filtered_out(session: Session) -> None:
    _add_tool(session, slug="cursor", roles=["backend"], tasks=["coding"])
    _add_tool(
        session,
        slug="salesforce",
        roles=["sales_manager"],
        tasks=["call_summaries", "scheduling"],
        priorities=["team_collaboration"],
    )
    session.commit()

    profile = FakeProfile(role="backend", tasks=["coding", "debugging"], priorities=["save_time"])
    rows = {r.slug for r in candidates_for(session, profile)}
    assert rows == {"cursor"}


def test_returns_distinct_rows_when_multiple_clauses_match(session: Session) -> None:
    """A tool that matches BOTH role AND task should appear once, not twice."""
    _add_tool(session, slug="cursor", roles=["backend"], tasks=["coding"])
    session.commit()

    profile = FakeProfile(role="backend", tasks=["coding"], priorities=[])
    rows = candidates_for(session, profile)
    assert len(rows) == 1


def test_role_override_takes_precedence(session: Session) -> None:
    """Test seam — caller can override the role filter without touching the
    profile (used by future endpoints to preview a different persona)."""
    _add_tool(session, slug="figma", roles=["ux_designer"])
    session.commit()

    profile = FakeProfile(role="backend")
    rows = candidates_for(session, profile, role_override="ux_designer")
    assert {r.slug for r in rows} == {"figma"}
