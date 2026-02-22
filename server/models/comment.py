"""Comment model – Beanie Document for the 'comments' collection."""

from datetime import datetime
from typing import Optional

from beanie import Document, PydanticObjectId
from pydantic import Field


class Comment(Document):
    """A comment on a recipe (optionally anonymous)."""

    recipe: PydanticObjectId
    user: Optional[PydanticObjectId] = None
    name: str = "Anonymous"
    email: str = ""
    body: str
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Settings:
        name = "comments"
        use_state_management = True
        indexes = []

    model_config = {"populate_by_name": True}
