"""/api/taxonomy — exposes the editorial taxonomy fixture to the FE.

Drives the four onboarding steps: SC-003 (departments), SC-004 (roles),
SC-005 (tasks), SC-006 (priorities). The frontend fetches this once and
caches it; cache-control reflects that.
"""

from __future__ import annotations

from fastapi import APIRouter, Response

from app.taxonomy import Taxonomy, get_taxonomy

router = APIRouter(prefix="/api/taxonomy", tags=["taxonomy"])


@router.get("", response_model=Taxonomy)
def get_taxonomy_endpoint(response: Response) -> Taxonomy:
    """Return the full taxonomy: departments → roles → task keys, plus the
    global tasks list and priorities list. Public — onboarding renders this
    before the user has a profile, and SC-002 (login) doesn't have a session
    yet either if a future variant ever needs it.

    Cached aggressively at the edge — the fixture only changes on deploy.
    """
    response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=86400"
    return get_taxonomy()
