"""/api/profiles/me — read or upsert the caller's onboarding answers."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUserDep, EnsuredCurrentUserDep
from app.core.cache import get_cache, invalidate_user_recommendations
from app.core.logging import get_logger
from app.db import get_db
from app.repos.profiles import get_profile, upsert_profile
from app.schemas.profile import ProfileIn, ProfileOut, ProfilePatch, validate_profile_fields

log = get_logger("app.profiles")


def _bust_recommendations(user_id: str) -> None:
    """BR-10: every successful profile write triggers a re-rank by
    dropping the per-user recommendations cache. The cache wrapper
    swallows transient failures, so a Redis blip never fails the
    profile write — the user just sees stale recs for up to 5min."""
    deleted = invalidate_user_recommendations(get_cache(), user_id)
    log.info("profiles.cache_invalidated", user_id=user_id, keys_deleted=deleted)


router = APIRouter(prefix="/api/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfileOut)
def get_my_profile(
    user: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> ProfileOut:
    """Return the caller's profile.

    Returns 404 when the user hasn't completed onboarding yet — the frontend
    uses that signal to redirect into `/onboarding` (per acceptance criteria
    'redirects to /dashboard if profile already exists').
    """
    profile = get_profile(db, user_id=user.user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="profile_not_found",
        )
    return ProfileOut.model_validate(profile)


@router.put("/me", response_model=ProfileOut)
def put_my_profile(
    payload: ProfileIn,
    user: EnsuredCurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> ProfileOut:
    """Upsert the caller's profile.

    Used by the final step of onboarding (SC-006 submit) and as a full-replace
    edit endpoint. The taxonomy validation is enforced by `ProfileIn`. We use
    `EnsuredCurrentUserDep` so a brand-new Clerk user who hits this endpoint
    before the `user.created` webhook fires gets their `users` row
    materialized first — otherwise the FK on `profiles.user_id → users` would
    fail.
    """
    profile = upsert_profile(
        db,
        user_id=user.user_id,
        department=payload.department,
        role=payload.role,
        tasks=payload.tasks,
        priorities=payload.priorities,
    )
    db.commit()
    db.refresh(profile)
    _bust_recommendations(user.user_id)
    return ProfileOut.model_validate(profile)


@router.patch("/me", response_model=ProfileOut)
def patch_my_profile(
    payload: ProfilePatch,
    user: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> ProfileOut:
    """Partial-update the caller's profile (auth-scoped, no IDOR — user_id
    comes from the JWT, never the request).

    PATCH is for editing an *existing* profile (the SC-015 inline-edit flow).
    A user without a profile gets 404 here — they should run the onboarding
    flow (PUT) instead. This keeps PATCH semantics honest: it doesn't
    silently create resources.

    Validation merges the patch onto the current row, then runs the same
    taxonomy rules PUT does. So `{"role": "frontend"}` against a profile
    whose department is "marketing" fails — role-must-be-under-department is
    enforced regardless of which side of the pair the patch touches.
    """
    profile = get_profile(db, user_id=user.user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="profile_not_found",
        )

    new_department = payload.department if payload.department is not None else profile.department
    new_role = payload.role if payload.role is not None else profile.role
    new_tasks = list(payload.tasks) if payload.tasks is not None else list(profile.tasks)
    new_priorities = (
        list(payload.priorities) if payload.priorities is not None else list(profile.priorities)
    )

    try:
        validate_profile_fields(
            department=new_department,
            role=new_role,
            tasks=new_tasks,
            priorities=new_priorities,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    profile.department = new_department
    profile.role = new_role
    profile.tasks = new_tasks
    profile.priorities = new_priorities
    db.flush()
    db.commit()
    db.refresh(profile)
    _bust_recommendations(user.user_id)
    return ProfileOut.model_validate(profile)
