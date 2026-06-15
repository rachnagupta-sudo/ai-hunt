"""Audit-log repository — append-only inserts."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def record_event(
    session: Session,
    *,
    event: str,
    user_id: str | None = None,
    meta: dict[str, Any] | None = None,
) -> AuditLog:
    """Append one row. Caller commits as part of their unit of work."""
    row = AuditLog(event=event, user_id=user_id, meta=meta or {})
    session.add(row)
    session.flush()
    return row


__all__ = ["record_event"]
