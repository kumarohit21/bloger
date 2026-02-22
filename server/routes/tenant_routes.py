"""Tenant management routes."""

import re
from typing import List, Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException

from dependencies import get_current_user, resolve_tenant
from models.tenant import Tenant
from models.user import User
from schemas.schemas import TenantCreate, TenantOut

router = APIRouter(prefix="/api/tenants", tags=["tenants"])


def _slugify(text: str) -> str:
    slug = text.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug


@router.get("", response_model=List[TenantOut])
async def list_tenants(user: User = Depends(get_current_user)):
    result = []
    for m in user.tenants:
        t = await Tenant.get(m.tenant)
        if t:
            result.append(
                TenantOut(
                    id=str(t.id),
                    name=t.name,
                    slug=t.slug,
                    role=m.role,
                )
            )
    return result


@router.post("", response_model=TenantOut)
async def create_tenant(
    body: TenantCreate,
    user: User = Depends(get_current_user),
):
    name = (body.name or "").strip()
    if not name:
        raise HTTPException(400, "Tenant name is required.")

    slug = _slugify(name)
    existing = await Tenant.find_one(Tenant.slug == slug)
    if existing:
        raise HTTPException(409, "Tenant slug already exists.")

    tenant = Tenant(name=name, slug=slug)
    await tenant.insert()

    # Make the creating user the owner
    user.tenants.append({"tenant": tenant.id, "role": "owner"})
    await user.save()

    return TenantOut(id=str(tenant.id), name=tenant.name, slug=tenant.slug, role="owner")
