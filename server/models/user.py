"""User model – Beanie Document for the 'users' collection."""

from datetime import datetime
from typing import List, Optional

from beanie import Document, PydanticObjectId
from passlib.hash import bcrypt as bcrypt_hash
from pydantic import BaseModel, Field


ROLE_HIERARCHY = {"owner": 4, "admin": 3, "editor": 2, "viewer": 1}


class Membership(BaseModel):
    """Embedded sub-document: a user's role in one tenant."""

    tenant: PydanticObjectId
    role: str = "viewer"  # owner | admin | editor | viewer


class User(Document):
    """Application user with multi-tenant memberships."""

    username: Optional[str] = None
    email: Optional[str] = None
    password_hash: Optional[str] = Field(default=None, alias="passwordHash")
    google_id: Optional[str] = Field(default=None, alias="googleId")
    display_name: str = Field(default="", alias="displayName")
    avatar_url: str = Field(default="", alias="avatarUrl")
    bio: str = ""
    tenants: List[Membership] = Field(default_factory=list)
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

    def role_in(self, tenant_id) -> Optional[str]:
        """Return the user's role string for *tenant_id*, or None."""
        target = str(tenant_id)
        for m in self.tenants:
            if str(m.tenant) == target:
                return m.role
        return None

    def has_role(self, tenant_id, required_role: str) -> bool:
        """True when user's role in *tenant_id* >= required_role."""
        user_role = self.role_in(tenant_id)
        if not user_role:
            return False
        return ROLE_HIERARCHY.get(user_role, 0) >= ROLE_HIERARCHY.get(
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
            "googleId": bool(self.google_id),
            "tenants": [
                {"tenant": str(m.tenant), "role": m.role} for m in self.tenants
            ],
        }
