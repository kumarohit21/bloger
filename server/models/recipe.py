"""Recipe model – Beanie Document for the 'recipes' collection."""

from datetime import datetime
from typing import Optional

from beanie import Document, PydanticObjectId
from pydantic import Field


class Recipe(Document):
    """A blog-style recipe article scoped to a tenant."""

    tenant: PydanticObjectId
    author: PydanticObjectId
    title: str
    slug: str
    summary: str = ""
    body: str = ""
    ingredients: str = ""
    steps: str = ""
    cook_time: str = Field(default="", alias="cookTime")
    servings: str = ""
    tags: str = ""
    image_url: str = Field(default="", alias="imageUrl")
    youtube_url: str = Field(default="", alias="youtubeUrl")
    published: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Settings:
        name = "recipes"
        use_state_management = True
        indexes = []

    model_config = {"populate_by_name": True}
