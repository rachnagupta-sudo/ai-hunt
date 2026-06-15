from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.taxonomy import get_taxonomy


class ProfileOut(BaseModel):
    """Profile DTO returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    user_id: str
    department: str
    role: str
    tasks: list[str]
    priorities: list[str]
    updated_at: datetime


# A free-text role sentinel. The FE sends `role="other"` when the user picked
# the "Something else?" path on SC-004; the recommender treats it as a
# low-signal role downstream. Free-text label capture is owned by a later
# task — `role` itself stays in the taxonomy domain plus this one sentinel.
ROLE_OTHER = "other"


class ProfileIn(BaseModel):
    """Payload for PUT /api/profiles/me — onboarding submit + profile edit.

    Validation rules:
      - department must be a known taxonomy department key
      - role must be a role under that department, OR the literal sentinel
        "other" (the SC-004 "Something else?" free-text path)
      - tasks must be ≥1, unique, every key resolves in the taxonomy's global
        task list
      - priorities must be ≥1, unique, every key resolves in the taxonomy's
        priority list

    Validation deliberately runs against `app.taxonomy.get_taxonomy()` rather
    than re-encoding the keys here — single source of truth.
    """

    department: str = Field(min_length=1, max_length=64)
    role: str = Field(min_length=1, max_length=64)
    tasks: list[str] = Field(min_length=1)
    priorities: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_against_taxonomy(self) -> ProfileIn:
        validate_profile_fields(
            department=self.department,
            role=self.role,
            tasks=self.tasks,
            priorities=self.priorities,
        )
        return self


def validate_profile_fields(
    *,
    department: str,
    role: str,
    tasks: list[str],
    priorities: list[str],
) -> None:
    """Run taxonomy validation against a full {dept, role, tasks, priorities}
    tuple. Raises ValueError on the first violation. Reused by ProfileIn and
    by the PATCH route (which merges incoming fields onto the current row
    before validating cross-field).
    """
    tx = get_taxonomy()

    if department not in tx.department_keys():
        raise ValueError(f"unknown department: {department!r}")

    valid_roles = tx.role_keys_for(department) | {ROLE_OTHER}
    if role not in valid_roles:
        raise ValueError(
            f"role {role!r} not valid for department {department!r}",
        )

    if len(set(tasks)) != len(tasks):
        raise ValueError("tasks must be unique")
    if not tasks:
        raise ValueError("tasks must not be empty")
    unknown_tasks = [t for t in tasks if t not in tx.task_keys()]
    if unknown_tasks:
        raise ValueError(f"unknown task keys: {unknown_tasks}")

    if len(set(priorities)) != len(priorities):
        raise ValueError("priorities must be unique")
    if not priorities:
        raise ValueError("priorities must not be empty")
    unknown_priorities = [p for p in priorities if p not in tx.priority_keys()]
    if unknown_priorities:
        raise ValueError(f"unknown priority keys: {unknown_priorities}")


class ProfilePatch(BaseModel):
    """Partial update for /api/profiles/me.

    Any subset of {department, role, tasks, priorities} is valid on the wire;
    the route merges the patch onto the current row and runs full taxonomy
    validation on the merged result. This is so a request like
    `{"role": "frontend"}` correctly fails when the existing department is
    `marketing`.

    Per-field shapes are still enforced here (lengths, list cardinality);
    cross-field rules live in `validate_profile_fields()`.
    """

    department: str | None = Field(default=None, min_length=1, max_length=64)
    role: str | None = Field(default=None, min_length=1, max_length=64)
    tasks: list[str] | None = Field(default=None, min_length=1)
    priorities: list[str] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _at_least_one_field(self) -> ProfilePatch:
        if all(v is None for v in (self.department, self.role, self.tasks, self.priorities)):
            raise ValueError("PATCH body must set at least one field")
        return self
