"""
FastAPI dependency functions for:
  - Current user (from session cookie)
  - Role-based access control
"""

from typing import Optional

from beanie import PydanticObjectId
from fastapi import Cookie, Depends, HTTPException

from auth import verify_session_token
from models.user import User


# ── Current user (optional – returns None for anonymous) ──

async def get_current_user_optional(
    session: Optional[str] = Cookie(default=None),
) -> Optional[User]:
    """Extract user from signed session cookie. Returns None if not logged in."""
    if not session:
        return None
    user_id = verify_session_token(session)
    if not user_id:
        return None
    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception:
        return None
    return user


# ── Current user (required – raises 401) ──

async def get_current_user(
    user: Optional[User] = Depends(get_current_user_optional),
) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


# ── Role-based access factories ──

def require_role(min_role: str):
    """
    Return a FastAPI dependency that enforces *min_role*.
    Usage:   admin_dep = require_role("admin")
             @router.post("/", dependencies=[Depends(admin_dep)])
    """

    async def _check(
        user: User = Depends(get_current_user),
    ):
        if not user.has_role(min_role):
            raise HTTPException(
                status_code=403,
                detail=f"Requires at least '{min_role}' role.",
            )
        return user

    return _check
