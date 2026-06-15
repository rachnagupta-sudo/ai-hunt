"""User repository — DB operations on the `users` table.

These helpers are kept thin (no business rules) so route handlers and the
upcoming `ensure_user` helper (E02-Th01-S02-T03) can compose them cleanly.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User

__all__ = [
    "ensure_user",
    "get_user",
    "list_users_pending_hard_delete",
    "soft_delete_user",
    "upsert_user",
]


def ensure_user(session: Session, *, user_id: str, email: str) -> User:
    """Idempotent upsert — the canonical way to materialize a Clerk user.

    Used by:
      - the Clerk webhook on user.created / user.updated
      - the JWT-verifier dependency, so a user who hits the API before the
        webhook lands isn't denied — we lazily materialize from the verified
        token.

    Semantics:
      - If no row exists: insert one. A concurrent insert from a parallel
        request loses the unique-constraint race; we catch the IntegrityError,
        roll back the savepoint, and re-fetch the winning row.
      - If a row exists: update `email` if it changed (Clerk is the source of
        truth) and clear `deleted_at` if set — re-creating an account after a
        soft delete restores it.
      - The caller is responsible for `session.commit()` so that ensure_user
        composes inside a larger unit of work.
    """
    user = session.get(User, user_id)
    if user is not None:
        changed = False
        if user.email != email:
            user.email = email
            changed = True
        if user.deleted_at is not None:
            user.deleted_at = None
            changed = True
        if changed:
            session.flush()
        return user

    # No row — try to insert. Use a SAVEPOINT so a concurrent insert losing
    # the unique-constraint race doesn't poison the outer transaction.
    sp = session.begin_nested()
    try:
        new_user = User(user_id=user_id, email=email)
        session.add(new_user)
        session.flush()
    except IntegrityError:
        sp.rollback()
        winner = session.get(User, user_id)
        if winner is None:
            # Extremely unlikely: collision wasn't on user_id. Re-raise so
            # callers see the real DB error rather than a confusing None.
            raise
        # Surface any drift the winning insert missed (e.g. email differs).
        if winner.email != email:
            winner.email = email
        if winner.deleted_at is not None:
            winner.deleted_at = None
        session.flush()
        return winner
    else:
        sp.commit()
        return new_user


# Backwards-compatible alias — earlier code (the Clerk webhook handler) was
# wired to upsert_user; ensure_user is the canonical entry point now.
upsert_user = ensure_user


def soft_delete_user(session: Session, *, user_id: str) -> User | None:
    """Mark the user deleted. Idempotent. Returns the row or None if unknown."""
    user = session.get(User, user_id)
    if user is None:
        return None
    if user.deleted_at is None:
        user.deleted_at = datetime.now(UTC)
    session.flush()
    return user


def get_user(session: Session, *, user_id: str) -> User | None:
    return session.get(User, user_id)


def list_users_pending_hard_delete(session: Session, *, before: datetime) -> list[User]:
    """Users whose `deleted_at < before`. Used by the daily GDPR cron."""
    stmt = select(User).where(User.deleted_at.is_not(None)).where(User.deleted_at < before)
    return list(session.scalars(stmt))
