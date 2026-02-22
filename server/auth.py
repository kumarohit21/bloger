"""
Authentication & authorisation utilities.

- Cookie-based session using itsdangerous signed cookies + MongoDB session store.
- Password auth via passlib bcrypt.
- Google OAuth 2.0 via authlib.
- RBAC dependency factories for FastAPI.
"""

from datetime import datetime, timedelta
from typing import Optional

from beanie import PydanticObjectId
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from config import settings
from models.user import User
from models.tenant import Tenant

# ── Session cookie signing ───────────────────────

_signer = URLSafeTimedSerializer(settings.session_secret)
SESSION_COOKIE = "session"
SESSION_MAX_AGE = 7 * 24 * 60 * 60  # 7 days in seconds


def create_session_token(user_id: str) -> str:
    """Sign a user id into a tamper-proof cookie value."""
    return _signer.dumps(user_id)


def verify_session_token(token: str) -> Optional[str]:
    """Return the user_id if token is valid & not expired, else None."""
    try:
        return _signer.loads(token, max_age=SESSION_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None


# ── Google OAuth helpers ────────────────────────

async def handle_google_user(profile: dict) -> User:
    """
    Find-or-create a user from a Google profile dict.
    Keys expected: sub (google id), email, name, picture.
    Mirrors the Node.js GoogleStrategy callback.
    """
    google_id = profile.get("sub") or profile.get("id")
    email = profile.get("email")
    display_name = profile.get("name", "")
    avatar_url = profile.get("picture", "")

    # 1. Find by Google ID
    user = await User.find_one(User.google_id == google_id)

    if not user and email:
        # 2. Link by email
        user = await User.find_one(User.email == email)
        if user:
            user.google_id = google_id
            if not user.display_name:
                user.display_name = display_name
            if not user.avatar_url:
                user.avatar_url = avatar_url
            await user.save()

    if not user:
        # 3. Brand new user → viewer in default tenant
        default_tenant = await Tenant.find_one(Tenant.slug == "default")
        tenants = []
        if default_tenant:
            tenants = [{"tenant": default_tenant.id, "role": "viewer"}]

        user = User(
            google_id=google_id,
            email=email,
            display_name=display_name,
            avatar_url=avatar_url,
            tenants=tenants,
        )
        await user.insert()

    return user
