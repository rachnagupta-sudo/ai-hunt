"""GET /api/compare?slugs=a,b,c[,d] — SC-009 side-by-side comparison.

Comma-separated slug list. 2..4 slugs (FR-9 / SC-009 cardinality). Auth-
gated. Order is preserved so the FE can render columns left-to-right in
the order the user picked them. Slugs that don't resolve are surfaced in
`missing` instead of 404'ing the whole call — one stale bookmark
shouldn't blank the comparison page.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUserDep
from app.db import get_db
from app.repos.tools import get_tools_by_slugs
from app.schemas.compare import CompareCard, CompareOut

router = APIRouter(prefix="/api/compare", tags=["compare"])

MIN_SLUGS = 2
MAX_SLUGS = 4


def _parse_slugs(raw: str) -> list[str]:
    """Split + trim + dedupe-preserving-order. Empty entries dropped."""
    seen: set[str] = set()
    out: list[str] = []
    for part in raw.split(","):
        s = part.strip()
        if not s or s in seen:
            continue
        seen.add(s)
        out.append(s)
    return out


@router.get("", response_model=CompareOut)
def get_compare(
    user: CurrentUserDep,  # noqa: ARG001 — gates the route
    db: Annotated[Session, Depends(get_db)],
    slugs: Annotated[
        str,
        Query(
            min_length=1,
            description="Comma-separated tool slugs (2..4 unique).",
        ),
    ],
) -> CompareOut:
    parsed = _parse_slugs(slugs)
    if len(parsed) < MIN_SLUGS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"need at least {MIN_SLUGS} unique slugs",
        )
    if len(parsed) > MAX_SLUGS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"at most {MAX_SLUGS} slugs allowed",
        )

    found = get_tools_by_slugs(db, slugs=parsed)
    items = [CompareCard.model_validate(found[s]) for s in parsed if s in found]
    missing = [s for s in parsed if s not in found]

    return CompareOut(items=items, missing=missing)
