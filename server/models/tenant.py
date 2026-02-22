"""Tenant model – Beanie Document for the 'tenants' collection."""

from datetime import datetime
from typing import Optional

from beanie import Document
from pydantic import BaseModel, Field


class TenantSettingsEmbed(BaseModel):
    """Embedded settings sub-document (not a separate collection)."""
    allow_public_comments: bool = Field(default=True, alias="allowPublicComments")
    recipes_per_page: int = Field(default=10, alias="recipesPerPage")

    model_config = {"populate_by_name": True}


class Tenant(Document):
    """Multi-tenant organisation / blog space."""

    name: str
    slug: str
    description: str = ""
    logo_url: str = Field(default="", alias="logoUrl")
    settings: TenantSettingsEmbed = Field(default_factory=TenantSettingsEmbed)
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Settings:
        name = "tenants"
        use_state_management = True
        indexes = []

    model_config = {"populate_by_name": True}
