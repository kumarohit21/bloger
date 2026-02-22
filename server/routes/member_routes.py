"""Tenant member management routes (list / invite / update role)."""

from typing import List, Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Path

from dependencies import get_current_user, require_role, resolve_tenant
from models.tenant import Tenant
from models.user import User
from schemas.schemas import (
    InviteOut,
    InviteRequest,
    MemberOut,
    OkOut,
    UpdateRoleRequest,
)

router = APIRouter(prefix="/api/tenants/{tenant_id}/members", tags=["members"])

# Pre-built role dependencies
_admin_dep = require_role("admin")
_owner_dep = require_role("owner")


async def _get_tenant_id(tenant_id: str = Path(...)) -> PydanticObjectId:
    return PydanticObjectId(tenant_id)


@router.get("", response_model=List[MemberOut])
async def list_members(
    tenant_id: str = Path(...),
    _user: User = Depends(_admin_dep),
):
    tid = PydanticObjectId(tenant_id)
    members = await User.find({"tenants.tenant": tid}).to_list()

    result = []
    for u in members:
        result.append(
            MemberOut(
                id=str(u.id),
                username=u.username,
                email=u.email,
                displayName=u.display_name,
                avatarUrl=u.avatar_url,
                role=u.role_in(tid),
            )
        )
    return result


@router.post("/invite", response_model=InviteOut)
async def invite_member(
    body: InviteRequest,
    tenant_id: str = Path(...),
    _user: User = Depends(_admin_dep),
):
    if not body.email:
        raise HTTPException(400, "Email required.")

    valid_roles = ["admin", "editor", "viewer"]
    assign_role = body.role if body.role in valid_roles else "viewer"
    tid = PydanticObjectId(tenant_id)

    user = await User.find_one(User.email == body.email)
    if not user:
        user = User(
            email=body.email,
            display_name=body.email.split("@")[0],
            tenants=[{"tenant": tid, "role": assign_role}],
        )
        await user.insert()
    else:
        existing = next(
            (m for m in user.tenants if str(m.tenant) == str(tid)), None
        )
        if existing:
            raise HTTPException(409, "User is already a member.")
        user.tenants.append({"tenant": tid, "role": assign_role})
        await user.save()

    return InviteOut(id=str(user.id), email=user.email or "", role=assign_role)


@router.put("/{user_id}", response_model=OkOut)
async def update_member_role(
    body: UpdateRoleRequest,
    tenant_id: str = Path(...),
    user_id: str = Path(...),
    _user: User = Depends(_owner_dep),
):
    valid_roles = ["admin", "editor", "viewer"]
    if body.role not in valid_roles:
        raise HTTPException(400, "Invalid role.")

    tid = PydanticObjectId(tenant_id)
    target = await User.get(PydanticObjectId(user_id))
    if not target:
        raise HTTPException(404, "User not found.")

    membership = next(
        (m for m in target.tenants if str(m.tenant) == str(tid)), None
    )
    if not membership:
        raise HTTPException(404, "User is not a member.")

    membership.role = body.role
    await target.save()
    return OkOut()
