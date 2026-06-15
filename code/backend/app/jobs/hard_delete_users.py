"""Daily GDPR hard-delete job.

Runs once a day. Finds users where `deleted_at < now() - GDPR_HARD_DELETE_AFTER_DAYS`
and:
  1. Calls Clerk's `DELETE /v1/users/{id}` so the upstream auth provider
     loses the account too.
  2. Hard-deletes the local `users` row. The DB cascades to:
       - `profiles` (ON DELETE CASCADE — already in place)
       - `bookmarks` / `reviews` / `assistant_*` — to be added when those
         tables land. They MUST declare ON DELETE CASCADE on their
         `user_id` FK so this job stays a single DELETE statement.
  3. Writes an `account.hard_delete` audit row (with user_id=NULL since the
     row is gone — the audit row references the old user_id in `meta`).

Failure modes we care about:
  - Clerk down / 5xx: log and skip *that user*. The next run retries. We
    do NOT delete the local row before Clerk acks (or returns 404 — Clerk
    already lost it), so a user can never end up deleted locally but
    revivable via Clerk session.
  - Clerk 404: treat as success (already gone upstream).

Wiring: Render runs this via a cron job `python -m app.jobs.hard_delete_users`
once a day. Locally you can `make be-cron-hard-delete`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.db import SessionLocal
from app.models.user import User
from app.repos.audit import record_event
from app.repos.users import list_users_pending_hard_delete

log = get_logger("app.jobs.hard_delete_users")


@dataclass(frozen=True, slots=True)
class HardDeleteResult:
    deleted: int
    skipped: int
    candidates: int


class _ClerkAPIError(Exception):
    """Anything other than 2xx or 404 from Clerk — we abort this user only."""


def _delete_clerk_user(
    *,
    user_id: str,
    settings: Settings,
    client: httpx.Client | None = None,
) -> None:
    """DELETE /v1/users/{id}. 404 means Clerk already lost it — that's fine.

    Skipped entirely when CLERK_SECRET_KEY is unset (test/dev). Logs a warning
    so it's loud in non-prod env.
    """
    if not settings.clerk_secret_key:
        log.warning("hard_delete.clerk_skipped_unconfigured", user_id=user_id)
        return

    url = f"{settings.clerk_api_base.rstrip('/')}/v1/users/{user_id}"
    headers = {"Authorization": f"Bearer {settings.clerk_secret_key}"}
    http = client or httpx.Client(timeout=10.0)
    close_after = client is None
    try:
        resp = http.delete(url, headers=headers)
    finally:
        if close_after:
            http.close()

    if resp.status_code == 404:
        log.info("hard_delete.clerk_already_gone", user_id=user_id)
        return
    if resp.status_code >= 300:
        raise _ClerkAPIError(f"Clerk DELETE returned {resp.status_code}: {resp.text[:200]}")


def hard_delete_users(
    *,
    session: Session | None = None,
    settings: Settings | None = None,
    now: datetime | None = None,
    http_client: httpx.Client | None = None,
) -> HardDeleteResult:
    """Run one pass of the cron. Idempotent (the candidate set is computed
    each run; an interrupted run resumes on the next).

    Caller can pass a Session/Settings/now for tests; defaults to the prod
    wiring otherwise.
    """
    settings = settings or get_settings()
    now = now or datetime.now(UTC)
    cutoff = now - timedelta(days=settings.gdpr_hard_delete_after_days)

    own_session = session is None
    db = session or SessionLocal()

    try:
        candidates = list_users_pending_hard_delete(db, before=cutoff)
        log.info(
            "hard_delete.scan",
            candidates=len(candidates),
            cutoff=cutoff.isoformat(),
        )

        deleted = 0
        skipped = 0
        for user in candidates:
            email = user.email
            user_id = user.user_id
            try:
                _delete_clerk_user(user_id=user_id, settings=settings, client=http_client)
            except (httpx.HTTPError, _ClerkAPIError) as exc:
                log.warning(
                    "hard_delete.clerk_failed",
                    user_id=user_id,
                    error=str(exc),
                )
                skipped += 1
                continue

            # Re-fetch in case the row was mutated; then DELETE.
            row = db.get(User, user_id)
            if row is None:
                # Race — already deleted. Nothing to do but audit.
                record_event(
                    db,
                    event="account.hard_delete.race",
                    user_id=None,
                    meta={"user_id": user_id, "email": email},
                )
                db.commit()
                continue

            db.delete(row)
            record_event(
                db,
                event="account.hard_delete",
                user_id=None,  # the user is gone — audit references via meta
                meta={
                    "user_id": user_id,
                    "email": email,
                    "deleted_at": row.deleted_at.isoformat() if row.deleted_at else None,
                },
            )
            db.commit()
            deleted += 1

        log.info(
            "hard_delete.done",
            candidates=len(candidates),
            deleted=deleted,
            skipped=skipped,
        )
        return HardDeleteResult(deleted=deleted, skipped=skipped, candidates=len(candidates))
    finally:
        if own_session:
            db.close()


def main() -> None:  # pragma: no cover - thin entrypoint
    configure_logging()
    result = hard_delete_users()
    log.info(
        "hard_delete.main_done",
        deleted=result.deleted,
        skipped=result.skipped,
        candidates=result.candidates,
    )


if __name__ == "__main__":  # pragma: no cover
    main()


__all__ = ["HardDeleteResult", "hard_delete_users", "main"]
