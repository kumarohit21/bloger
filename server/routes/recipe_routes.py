"""Recipe CRUD + search routes."""

import re
import secrets
from datetime import datetime
from typing import Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from dependencies import (
    get_current_user,
    get_current_user_optional,
    require_role,
    resolve_tenant,
    resolve_tenant_id,
)
from models.recipe import Recipe
from models.tenant import Tenant
from models.user import User
from schemas.schemas import (
    OkOut,
    RecipeCreate,
    RecipeCreatedOut,
    RecipeListOut,
    RecipeOut,
    RecipeUpdate,
    SearchResultOut,
)

router = APIRouter(prefix="/api/recipes", tags=["recipes"])

_editor_dep = require_role("editor")
_admin_dep = require_role("admin")


# ── Helpers ──

def _slugify(text: str) -> str:
    slug = text.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def _nanoid(size: int = 4) -> str:
    return secrets.token_hex(size // 2 + 1)[:size]


async def _ensure_unique_slug(tenant_id: PydanticObjectId, base_slug: str) -> str:
    slug = base_slug
    existing = await Recipe.find_one(
        Recipe.tenant == tenant_id, Recipe.slug == slug
    )
    while existing:
        slug = f"{base_slug}-{_nanoid(4)}"
        existing = await Recipe.find_one(
            Recipe.tenant == tenant_id, Recipe.slug == slug
        )
    return slug


def _recipe_to_json(r: Recipe) -> dict:
    """Convert Recipe document to frontend-compatible dict (snake_case keys)."""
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


# ── GET /api/recipes ──

@router.get("")
async def list_recipes(
    page: int = Query(default=1, ge=1),
    per: int = Query(default=10, ge=1, le=50),
    tag: Optional[str] = Query(default=None),
    all: Optional[str] = Query(default=None),
    user: Optional[User] = Depends(get_current_user_optional),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    tenant_id = tenant.id if tenant else None
    is_privileged = user and tenant_id and user.has_role(tenant_id, "editor")
    show_all = is_privileged and all == "1"

    skip = (page - 1) * per
    filt: dict = {"tenant": tenant_id}
    if not show_all:
        filt["published"] = True
    if tag:
        filt["tags"] = {"$regex": tag.strip(), "$options": "i"}

    total = await Recipe.find(filt).count()
    recipes = (
        await Recipe.find(filt)
        .sort("-created_at")
        .skip(skip)
        .limit(per)
        .to_list()
    )

    return {
        "page": page,
        "per": per,
        "total": total,
        "recipes": [_recipe_to_json(r) for r in recipes],
    }


# ── GET /api/recipes/:slug ──

@router.get("/{slug}")
async def get_recipe(
    slug: str,
    user: Optional[User] = Depends(get_current_user_optional),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    tenant_id = tenant.id if tenant else None
    is_privileged = user and tenant_id and user.has_role(tenant_id, "editor")

    recipe = await Recipe.find_one(
        Recipe.tenant == tenant_id, Recipe.slug == slug
    )
    if not recipe:
        raise HTTPException(404, "Recipe not found.")
    if not recipe.published and not is_privileged:
        raise HTTPException(404, "Recipe not found.")

    return _recipe_to_json(recipe)


# ── POST /api/recipes ──

@router.post("", response_model=RecipeCreatedOut)
async def create_recipe(
    body: RecipeCreate,
    user: User = Depends(_editor_dep),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    tenant_id = tenant.id if tenant else None
    if not body.title or not body.summary:
        raise HTTPException(400, "Title and summary are required.")

    base_slug = _slugify(body.title) or _nanoid(6)
    slug = await _ensure_unique_slug(tenant_id, base_slug)

    recipe = Recipe(
        tenant=tenant_id,
        author=user.id,
        title=body.title.strip(),
        slug=slug,
        summary=body.summary.strip(),
        body=body.body or "",
        ingredients=(body.ingredients or "").strip(),
        steps=(body.steps or "").strip(),
        cook_time=(body.cook_time or "").strip(),
        servings=(body.servings or "").strip(),
        tags=(body.tags or "").strip(),
        image_url=(body.image_url or "").strip(),
        youtube_url=(body.youtube_url or "").strip(),
        published=bool(body.published),
    )
    await recipe.insert()

    return RecipeCreatedOut(id=str(recipe.id), slug=recipe.slug)


# ── PUT /api/recipes/:id ──

@router.put("/{recipe_id}", response_model=OkOut)
async def update_recipe(
    recipe_id: str,
    body: RecipeUpdate,
    user: User = Depends(_editor_dep),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    tenant_id = tenant.id if tenant else None
    recipe = await Recipe.find_one(
        Recipe.id == PydanticObjectId(recipe_id), Recipe.tenant == tenant_id
    )
    if not recipe:
        raise HTTPException(404, "Recipe not found.")

    # Editors can only edit their own; admins/owners can edit any
    is_admin = user.has_role(tenant_id, "admin")
    if not is_admin and str(recipe.author) != str(user.id):
        raise HTTPException(403, "You can only edit your own recipes.")

    if not body.title or not body.summary:
        raise HTTPException(400, "Title and summary are required.")

    recipe.title = body.title.strip()
    recipe.summary = body.summary.strip()
    recipe.body = body.body or ""
    recipe.ingredients = (body.ingredients or "").strip()
    recipe.steps = (body.steps or "").strip()
    recipe.cook_time = (body.cook_time or "").strip()
    recipe.servings = (body.servings or "").strip()
    recipe.tags = (body.tags or "").strip()
    recipe.image_url = (body.image_url or "").strip()
    recipe.youtube_url = (body.youtube_url or "").strip()
    recipe.published = bool(body.published)
    recipe.updated_at = datetime.utcnow()

    await recipe.save()
    return OkOut()


# ── DELETE /api/recipes/:id ──

@router.delete("/{recipe_id}", response_model=OkOut)
async def delete_recipe(
    recipe_id: str,
    _user: User = Depends(_admin_dep),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    from models.comment import Comment

    tenant_id = tenant.id if tenant else None
    rid = PydanticObjectId(recipe_id)

    await Recipe.find(Recipe.id == rid, Recipe.tenant == tenant_id).delete()
    await Comment.find(Comment.recipe == rid).delete()
    return OkOut()
