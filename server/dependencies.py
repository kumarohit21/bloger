"""
FastAPI dependency functions for:
  - Current user (from session cookie)
  - Tenant resolution
  - Role-based access control
"""

from typing import Optional

from beanie import PydanticObjectId
from bson import ObjectId
from fastapi import Cookie, Depends, Header, HTTPException, Query, Request

from auth import verify_session_token
from models.tenant import Tenant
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


# ── Tenant resolution ──

async def resolve_tenant(
    request: Request,
    user: Optional[User] = Depends(get_current_user_optional),
    x_tenant_id: Optional[str] = Header(default=None),
    tenant: Optional[str] = Query(default=None, alias="tenant"),
) -> Optional[Tenant]:
    """
    Resolve active tenant using the same priority as the Node backend:
      1. X-Tenant-Id header
      2. ?tenant query param
      3. User's first tenant membership
      4. Default tenant
    """
    raw = x_tenant_id or tenant

    if raw:
        t = None
        if ObjectId.is_valid(raw):
            t = await Tenant.get(PydanticObjectId(raw))
        if not t:
            t = await Tenant.find_one(Tenant.slug == raw)
        if t:
            return t

    # Fall back to user's first tenant
    if user and user.tenants:
        first_tid = user.tenants[0].tenant
        t = await Tenant.get(first_tid)
        if t:
            return t

    # Fall back to default tenant
    return await Tenant.find_one(Tenant.slug == "default")


# ── Tenant ID shortcut ──

async def resolve_tenant_id(
    t: Optional[Tenant] = Depends(resolve_tenant),
) -> Optional[PydanticObjectId]:
    return t.id if t else None


# ── Role-based access factories ──

def require_role(min_role: str):
    """
    Return a FastAPI dependency that enforces *min_role* in the active tenant.
    Usage:   editor_dep = require_role("editor")
             @router.post("/", dependencies=[Depends(editor_dep)])
    """

    async def _check(
        user: User = Depends(get_current_user),
        tenant: Optional[Tenant] = Depends(resolve_tenant),
    ):
        if not tenant:
            raise HTTPException(status_code=400, detail="No tenant selected.")
        if not user.has_role(tenant.id, min_role):
            raise HTTPException(
                status_code=403,
                detail=f"Requires at least '{min_role}' role.",
            )
        return user

    return _check
