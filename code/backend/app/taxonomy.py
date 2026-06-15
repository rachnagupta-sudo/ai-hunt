"""Taxonomy loader.

The 4-step onboarding flow is driven by a JSON fixture
(`code/backend/data/taxonomy.json`):
  - 14 departments
  - 4–6 roles per department
  - 10 task chips per role
  - 8 priority chips total

This module loads, validates, and caches that fixture. Callers just import
`get_taxonomy()` — it returns a fully-typed model.

Validation rules enforced at load time (so the fixture can never get into a
weird shape silently):
  * 14 departments
  * every role's `tasks` reference task keys that exist in the global
    `tasks` list
  * every role has at least 10 tasks (per SC-005 acceptance)
  * exactly 8 priorities (per SC-006 acceptance)
  * all keys unique within their level (depts, roles within a dept,
    tasks, priorities)
  * all keys are simple slugs (lowercase, digits, underscore)
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, field_validator, model_validator

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "taxonomy.json"

EXPECTED_DEPARTMENTS = 14
MIN_TASKS_PER_ROLE = 10
EXPECTED_PRIORITIES = 8

_SLUG_RE = re.compile(r"^[a-z][a-z0-9_]*$")


class TaxonomyTask(BaseModel):
    key: str
    label: str

    @field_validator("key")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not _SLUG_RE.match(v):
            raise ValueError(f"task key must be a snake_case slug, got {v!r}")
        return v


class TaxonomyPriority(BaseModel):
    key: str
    label: str

    @field_validator("key")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not _SLUG_RE.match(v):
            raise ValueError(f"priority key must be a snake_case slug, got {v!r}")
        return v


class TaxonomyRole(BaseModel):
    key: str
    label: str
    tasks: list[str] = Field(min_length=MIN_TASKS_PER_ROLE)

    @field_validator("key")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not _SLUG_RE.match(v):
            raise ValueError(f"role key must be a snake_case slug, got {v!r}")
        return v

    @field_validator("tasks")
    @classmethod
    def _unique(cls, v: list[str]) -> list[str]:
        if len(set(v)) != len(v):
            raise ValueError(f"role tasks must be unique, got {v!r}")
        return v


class TaxonomyDepartment(BaseModel):
    key: str
    label: str
    description: str = ""
    roles: list[TaxonomyRole]

    @field_validator("key")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not _SLUG_RE.match(v):
            raise ValueError(f"department key must be a snake_case slug, got {v!r}")
        return v

    @field_validator("roles")
    @classmethod
    def _unique_role_keys(cls, v: list[TaxonomyRole]) -> list[TaxonomyRole]:
        keys = [r.key for r in v]
        if len(set(keys)) != len(keys):
            raise ValueError("role keys must be unique within a department")
        return v


class Taxonomy(BaseModel):
    """The shape of `data/taxonomy.json` after validation."""

    schema_version: int = Field(default=1, alias="$schema_version")
    departments: list[TaxonomyDepartment]
    tasks: list[TaxonomyTask]
    priorities: list[TaxonomyPriority]

    model_config = {"populate_by_name": True}

    @model_validator(mode="after")
    def _check_global_invariants(self) -> Taxonomy:
        if len(self.departments) != EXPECTED_DEPARTMENTS:
            raise ValueError(
                f"expected {EXPECTED_DEPARTMENTS} departments, got {len(self.departments)}"
            )
        if len(self.priorities) != EXPECTED_PRIORITIES:
            raise ValueError(
                f"expected {EXPECTED_PRIORITIES} priorities, got {len(self.priorities)}"
            )

        # Department keys unique
        dept_keys = [d.key for d in self.departments]
        if len(set(dept_keys)) != len(dept_keys):
            raise ValueError("department keys must be unique")

        # Task keys unique
        task_keys = {t.key for t in self.tasks}
        if len(task_keys) != len(self.tasks):
            raise ValueError("task keys must be unique")

        # Priority keys unique
        priority_keys = [p.key for p in self.priorities]
        if len(set(priority_keys)) != len(priority_keys):
            raise ValueError("priority keys must be unique")

        # Every role's tasks must exist in the global task list.
        unknown: set[str] = set()
        for d in self.departments:
            for r in d.roles:
                for t in r.tasks:
                    if t not in task_keys:
                        unknown.add(t)
        if unknown:
            raise ValueError(
                f"role tasks reference unknown task keys: {sorted(unknown)}",
            )

        return self

    # Convenience accessors used by API routes / validators.

    def department_keys(self) -> set[str]:
        return {d.key for d in self.departments}

    def role_keys_for(self, department_key: str) -> set[str]:
        for d in self.departments:
            if d.key == department_key:
                return {r.key for r in d.roles}
        return set()

    def task_keys(self) -> set[str]:
        return {t.key for t in self.tasks}

    def priority_keys(self) -> set[str]:
        return {p.key for p in self.priorities}


def load_taxonomy(path: Path = DATA_PATH) -> Taxonomy:
    """Load + validate the taxonomy fixture from disk. Uncached."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return Taxonomy.model_validate(raw)


@lru_cache(maxsize=1)
def get_taxonomy() -> Taxonomy:
    """Process-wide cached accessor used by routes / dependencies."""
    return load_taxonomy()


__all__ = [
    "Taxonomy",
    "TaxonomyDepartment",
    "TaxonomyPriority",
    "TaxonomyRole",
    "TaxonomyTask",
    "get_taxonomy",
    "load_taxonomy",
]
