"""/api/account — account-level operations (delete)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import CurrentUserDep
from app.core.logging import get_logger
from app.db import get_db
from app.repos.audit import record_event
from app.repos.users import get_user, soft_delete_user

log = get_logger("app.account")

router = APIRouter(prefix="/api/account", tags=["account"])


class AccountDeleteIn(BaseModel):
    """Body for POST /api/account/delete.

    The story acceptance says 'Delete my account requires email confirmation'.
    We require the caller to retype their account email — the FE shows a
    modal where the user types the email; the route verifies it matches the
    JWT-asserted email before flipping the soft-delete flag.

    `confirm_email` is a free-text echo. Case-insensitive comparison so we
    don't trip the user up on capitalization.
    """

    confirm_email: str = Field(min_length=3, max_length=320)


@router.post("/delete", status_code=status.HTTP_200_OK)
def delete_my_account(
    payload: AccountDeleteIn,
    user: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Soft-delete the caller's account.

    Sets `users.deleted_at` so the caller's session-scoped data is hidden
    immediately; the daily cron in E02-Th03-S01-T03 hard-deletes after 30
    days and cascades to `profiles`, `bookmarks`, `reviews`,
    `assistant_*`. An audit_log entry is written so we have a record of the
    deletion request.

    422 when the typed-email confirmation doesn't match the JWT's email.
    Idempotent — re-deleting a deleted account returns 200 without changing
    deleted_at, so a retried request from a flaky network never panics the
    user.
    """
    if user.email is None:
        # Without an email on the token we can't enforce confirmation; refuse
        # rather than silently bypass the safety check.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="account_email_unavailable",
        )

    if payload.confirm_email.strip().casefold() != user.email.casefold():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="email_confirmation_mismatch",
        )

    row = get_user(db, user_id=user.user_id)
    if row is None:
        # JWT verified, but no DB row — webhook hasn't materialized the
        # account yet. Treat the delete as "nothing to do" rather than
        # creating a row just to delete it. Audit the attempt.
        record_event(
            db,
            event="account.delete.no_user_row",
            user_id=user.user_id,
            meta={"email": user.email},
        )
        db.commit()
        return {"status": "ok", "action": "noop"}

    soft_delete_user(db, user_id=user.user_id)
    record_event(
        db,
        event="account.delete",
        user_id=user.user_id,
        meta={"email": user.email},
    )
    db.commit()

    log.info("account.delete", user_id=user.user_id)
    return {"status": "ok", "action": "soft_delete"}
