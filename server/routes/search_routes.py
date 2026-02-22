"""Search route – mounted at /api/search (top-level, not under /api/recipes)."""

from typing import Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from dependencies import get_current_user_optional, resolve_tenant
from models.recipe import Recipe
from models.tenant import Tenant
from models.user import User

router = APIRouter(prefix="/api", tags=["search"])


def _recipe_to_json(r: Recipe) -> dict:
    created = int(r.created_at.timestamp() * 1000) if r.created_at else 0
    updated = int(r.updated_at.timestamp() * 1000) if r.updated_at else 0
    return {
        "id": str(r.id),
        "title": r.title,
        "slug": r.slug,
        "summary": r.summary,
        "body": r.body,
        "ingredients": r.ingredients,
        "steps": r.steps,
        "cook_time": r.cook_time,
        "servings": r.servings,
        "tags": r.tags,
        "image_url": r.image_url,
        "youtube_url": r.youtube_url,
        "published": r.published,
        "created_at": created,
        "updated_at": updated,
        "author": str(r.author) if r.author else None,
        "tenant": str(r.tenant) if r.tenant else None,
    }


@router.get("/search")
async def search(
    q: str = Query(..., min_length=1),
    page: int = Query(default=1, ge=1),
    per: int = Query(default=10, ge=1, le=50),
    user: Optional[User] = Depends(get_current_user_optional),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    tenant_id = tenant.id if tenant else None
    is_privileged = user and tenant_id and user.has_role(tenant_id, "editor")

    skip = (page - 1) * per
    filt: dict = {"tenant": tenant_id, "$text": {"$search": q}}
    if not is_privileged:
        filt["published"] = True

    col = Recipe.get_motor_collection()
    total = await col.count_documents(filt)
    pipeline = [
        {"$match": filt},
        {"$addFields": {"score": {"$meta": "textScore"}}},
        {"$sort": {"score": {"$meta": "textScore"}}},
        {"$skip": skip},
        {"$limit": per},
    ]
    cursor = col.aggregate(pipeline)
    raw_docs = await cursor.to_list(length=per)

    recipes = []
    for doc in raw_docs:
        r = Recipe.model_validate(doc)
        r.id = doc["_id"]
        recipes.append(_recipe_to_json(r))

    return {
        "q": q,
        "page": page,
        "per": per,
        "total": total,
        "recipes": recipes,
    }
