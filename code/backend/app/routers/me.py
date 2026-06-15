from fastapi import APIRouter

from app.core.auth import CurrentUserDep

router = APIRouter(tags=["me"])


@router.get("/api/me")
def me(user: CurrentUserDep) -> dict[str, object]:
    """Return the verified Clerk session for this request.

    Useful as a smoke test for the auth middleware end-to-end. All other
    authenticated routes use the same `CurrentUserDep` dependency.
    """
    return {"user_id": user.user_id, "email": user.email}
