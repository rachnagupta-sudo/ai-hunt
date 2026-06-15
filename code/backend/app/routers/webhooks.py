"""Clerk webhook receiver.

Clerk delivers webhook events via Svix. Each request carries:
  - svix-id        — unique message id
  - svix-timestamp — unix seconds the message was generated
  - svix-signature — HMAC-SHA256 signatures (one or more, space-separated,
                     each prefixed with a version, e.g. "v1,...")

We pass the raw request body and these headers to `svix.webhooks.Webhook`
which does the constant-time comparison and replay window check. We MUST
verify against the raw bytes — any JSON re-serialization breaks the HMAC.

Spec: https://docs.svix.com/receiving/verifying-payloads/how

Events handled:
  - user.created → upsert into `users` (idempotent)
  - user.deleted → soft-delete (set deleted_at; daily cron hard-deletes after 30d)
  - user.updated → upsert with the new email (idempotent)

Anything else is logged and 200'd so Svix doesn't retry forever.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session
from svix.webhooks import Webhook, WebhookVerificationError

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db import get_db
from app.repos.users import ensure_user, soft_delete_user

log = get_logger("app.webhooks")

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


def _verify_svix_or_401(
    *,
    body: bytes,
    settings: Settings,
    svix_id: str | None,
    svix_timestamp: str | None,
    svix_signature: str | None,
) -> dict[str, Any]:
    if not settings.clerk_webhook_signing_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook signing secret not configured",
        )
    if not (svix_id and svix_timestamp and svix_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing svix-* headers",
        )

    try:
        wh = Webhook(settings.clerk_webhook_signing_secret)
        payload = wh.verify(
            body,
            {
                "svix-id": svix_id,
                "svix-timestamp": svix_timestamp,
                "svix-signature": svix_signature,
            },
        )
    except WebhookVerificationError as exc:
        log.warning("webhook.clerk.invalid_signature", svix_id=svix_id, error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid signature",
        ) from exc

    if isinstance(payload, dict):
        return payload
    # Defensive: svix.verify() returns the parsed JSON; if a future version
    # ever returns bytes/str, fall through to a manual parse.
    parsed: dict[str, Any] = json.loads(body.decode("utf-8"))
    return parsed


def _primary_email(data: dict[str, Any]) -> str | None:
    """Extract the primary email from a Clerk user payload.

    Clerk's user payloads carry `email_addresses: [{id, email_address}, ...]`
    plus a `primary_email_address_id`. We resolve the primary; fall back to the
    first address; fall back to a top-level `email` (defensive — older
    payloads).
    """
    primary_id = data.get("primary_email_address_id")
    addresses = data.get("email_addresses") or []
    if primary_id:
        for a in addresses:
            if a.get("id") == primary_id and a.get("email_address"):
                return str(a["email_address"])
    for a in addresses:
        if a.get("email_address"):
            return str(a["email_address"])
    top = data.get("email")
    return str(top) if top else None


@router.post("/clerk", status_code=status.HTTP_200_OK)
async def clerk_webhook(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    svix_id: Annotated[str | None, Header(alias="svix-id")] = None,
    svix_timestamp: Annotated[str | None, Header(alias="svix-timestamp")] = None,
    svix_signature: Annotated[str | None, Header(alias="svix-signature")] = None,
) -> dict[str, str]:
    body = await request.body()

    payload = _verify_svix_or_401(
        body=body,
        settings=settings,
        svix_id=svix_id,
        svix_timestamp=svix_timestamp,
        svix_signature=svix_signature,
    )

    event_type = str(payload.get("type") or "")
    data = payload.get("data") or {}
    user_id = str(data.get("id") or "")

    if not event_type:
        raise HTTPException(status_code=400, detail="Missing event type")

    log.info(
        "webhook.clerk.received",
        event_type=event_type,
        user_id=user_id,
        svix_id=svix_id,
    )

    if event_type in {"user.created", "user.updated"}:
        if not user_id:
            raise HTTPException(status_code=400, detail="user payload missing 'id'")
        email = _primary_email(data)
        if not email:
            raise HTTPException(status_code=400, detail="user payload missing email")
        ensure_user(db, user_id=user_id, email=email)
        db.commit()
        return {"status": "ok", "action": "upsert"}

    if event_type == "user.deleted":
        if not user_id:
            raise HTTPException(status_code=400, detail="user payload missing 'id'")
        soft_delete_user(db, user_id=user_id)
        db.commit()
        return {"status": "ok", "action": "soft_delete"}

    # Unknown event — ack so Svix stops retrying. Logged above.
    return {"status": "ok", "action": "ignored"}
