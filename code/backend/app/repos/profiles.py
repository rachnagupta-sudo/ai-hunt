"""Profile repository — DB ops on the `profiles` table."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.profile import Profile


def get_profile(session: Session, *, user_id: str) -> Profile | None:
    return session.get(Profile, user_id)


def upsert_profile(
    session: Session,
    *,
    user_id: str,
    department: str,
    role: str,
    tasks: list[str],
    priorities: list[str],
) -> Profile:
    """Insert or replace a profile. Idempotent. Caller commits."""
    profile = session.get(Profile, user_id)
    if profile is None:
        profile = Profile(
            user_id=user_id,
            department=department,
            role=role,
            tasks=list(tasks),
            priorities=list(priorities),
        )
        session.add(profile)
    else:
        profile.department = department
        profile.role = role
        profile.tasks = list(tasks)
        profile.priorities = list(priorities)
    session.flush()
    return profile


__all__ = ["get_profile", "upsert_profile"]
