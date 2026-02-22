"""Pydantic request / response schemas for all API endpoints."""

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field


# ── Auth ─────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class MembershipOut(BaseModel):
    tenant: Any  # ObjectId serialised as str
    role: str


class UserOut(BaseModel):
    id: str
    username: Optional[str] = None
    displayName: str = ""
    email: Optional[str] = None
    avatarUrl: str = ""
    role: Optional[str] = None
    tenants: List[MembershipOut] = []
    googleLinked: bool = False


class GoogleEnabledOut(BaseModel):
    enabled: bool


# ── Tenant ───────────────────────────────────────

class TenantCreate(BaseModel):
    name: str


class TenantOut(BaseModel):
    id: str
    name: str
    slug: str
    role: str


# ── Members ──────────────────────────────────────

class MemberOut(BaseModel):
    id: str
    username: Optional[str] = None
    email: Optional[str] = None
    displayName: str = ""
    avatarUrl: str = ""
    role: Optional[str] = None


class InviteRequest(BaseModel):
    email: str
    role: Optional[str] = "viewer"


class InviteOut(BaseModel):
    id: str
    email: str
    role: str


class UpdateRoleRequest(BaseModel):
    role: str


# ── Recipe ───────────────────────────────────────

class RecipeCreate(BaseModel):
    title: str
    summary: str
    body: str = ""
    ingredients: str = ""
    steps: str = ""
    cook_time: str = ""
    servings: str = ""
    tags: str = ""
    image_url: str = ""
    youtube_url: str = ""
    published: bool = False


class RecipeUpdate(RecipeCreate):
    pass


class RecipeOut(BaseModel):
    id: str
    title: str
    slug: str
    summary: str = ""
    body: str = ""
    ingredients: str = ""
    steps: str = ""
    cook_time: str = ""
    servings: str = ""
    tags: str = ""
    image_url: str = ""
    youtube_url: str = ""
    published: bool = False
    created_at: int = 0
    updated_at: int = 0
    author: Any = None
    tenant: Any = None


class RecipeListOut(BaseModel):
    page: int
    per: int
    total: int
    recipes: List[RecipeOut]


class RecipeCreatedOut(BaseModel):
    id: str
    slug: str


class SearchResultOut(BaseModel):
    q: str
    page: int
    per: int
    total: int
    recipes: List[RecipeOut]


# ── Comment ──────────────────────────────────────

class CommentCreate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    body: str


class CommentOut(BaseModel):
    id: str
    name: str
    body: str
    created_at: int = 0


class CommentCreatedOut(BaseModel):
    id: str
    recipe_id: str
    name: str
    body: str
    created_at: int = 0


# ── Upload ───────────────────────────────────────

class UploadOut(BaseModel):
    url: str
    storage: str


# ── Generic ──────────────────────────────────────

class OkOut(BaseModel):
    ok: bool = True


class ErrorOut(BaseModel):
    error: str
