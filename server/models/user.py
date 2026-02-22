"""User model – Beanie Document for the 'users' collection."""

from datetime import datetime
from typing import Optional

from beanie import Document
from passlib.hash import bcrypt as bcrypt_hash
from pydantic import Field


ROLE_HIERARCHY = {"admin": 2, "viewer": 1}


class User(Document):
    """Application user with a single global role."""

    username: Optional[str] = None
    email: Optional[str] = None
    password_hash: Optional[str] = Field(default=None, alias="passwordHash")
    google_id: Optional[str] = Field(default=None, alias="googleId")
    display_name: str = Field(default="", alias="displayName")
    avatar_url: str = Field(default="", alias="avatarUrl")
    bio: str = ""
    role: str = "viewer"  # admin | viewer
    created_at: datetime = Field(default_factory=datetime.utcnow, alias="createdAt")
    updated_at: datetime = Field(default_factory=datetime.utcnow, alias="updatedAt")

    class Settings:
        name = "users"
        use_state_management = True
        indexes = []

    model_config = {"populate_by_name": True}

    # ── Password helpers ──────────────────────────

    def set_password(self, plaintext: str) -> None:
        self.password_hash = bcrypt_hash.using(rounds=12).hash(plaintext)

    def check_password(self, plaintext: str) -> bool:
        if not self.password_hash:
            return False
        return bcrypt_hash.verify(plaintext, self.password_hash)

    # ── Role helpers ──────────────────────────────

    def has_role(self, required_role: str) -> bool:
        """True when user's role >= required_role in the hierarchy."""
        return ROLE_HIERARCHY.get(self.role, 0) >= ROLE_HIERARCHY.get(
            required_role, 0
        )

    def to_public(self) -> dict:
        """Return a JSON-safe dict (no password hash)."""
        return {
            "id": str(self.id),
            "username": self.username,
            "email": self.email,
            "displayName": self.display_name,
            "avatarUrl": self.avatar_url,
            "bio": self.bio,
            "role": self.role,
            "googleId": bool(self.google_id),
        }
