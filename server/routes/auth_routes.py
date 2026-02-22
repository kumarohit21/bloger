"""Auth routes – login / me / logout / Google OAuth."""

from typing import Optional

from authlib.integrations.starlette_client import OAuth
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from starlette.responses import RedirectResponse

from auth import (
    create_session_token,
    handle_google_user,
    SESSION_COOKIE,
    SESSION_MAX_AGE,
)
from config import settings
from dependencies import (
    get_current_user,
    get_current_user_optional,
    resolve_tenant,
)
from models.tenant import Tenant
from models.user import User
from schemas.schemas import (
    ErrorOut,
    GoogleEnabledOut,
    LoginRequest,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# ── Google OAuth client (lazy init) ──

_oauth: Optional[OAuth] = None


def _get_oauth() -> OAuth:
    global _oauth
    if _oauth is None:
        _oauth = OAuth()
        if settings.google_configured:
            _oauth.register(
                name="google",
                client_id=settings.google_client_id,
                client_secret=settings.google_client_secret,
                server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
                client_kwargs={"scope": "openid email profile"},
            )
    return _oauth


# ── Helper to build user response dict ──

def _user_response(user: User, tenant: Optional[Tenant]) -> dict:
    role = None
    if tenant:
        role = user.role_in(tenant.id)
    if not role and user.tenants:
        role = user.tenants[0].role

    return {
        "id": str(user.id),
        "username": user.username or user.display_name,
        "displayName": user.display_name,
        "email": user.email,
        "avatarUrl": user.avatar_url,
        "role": role,
        "tenants": [
            {"tenant": str(m.tenant), "role": m.role} for m in user.tenants
        ],
        "googleLinked": bool(user.google_id),
    }


def _set_session_cookie(response: Response, user_id: str) -> None:
    token = create_session_token(user_id)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=SESSION_MAX_AGE,
    )


# ── GET /api/auth/me ──

@router.get("/me")
async def me(
    user: Optional[User] = Depends(get_current_user_optional),
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    if not user:
        return None
    return _user_response(user, tenant)


# ── POST /api/auth/login ──

@router.post("/login")
async def login(
    body: LoginRequest,
    response: Response,
    tenant: Optional[Tenant] = Depends(resolve_tenant),
):
    if not body.username or not body.password:
        raise HTTPException(400, "Username and password required.")

    user = await User.find_one(User.username == body.username)
    if not user:
        raise HTTPException(401, "Invalid credentials.")
    if not user.check_password(body.password):
        raise HTTPException(401, "Invalid credentials.")

    _set_session_cookie(response, str(user.id))
    return _user_response(user, tenant)


# ── POST /api/auth/logout ──

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


# ── GET /api/auth/google-enabled ──

@router.get("/google-enabled")
async def google_enabled():
    return {"enabled": settings.google_configured}


# ── Google OAuth routes (mounted at top-level, not under /api) ──

google_router = APIRouter(tags=["google-oauth"])


@google_router.get("/auth/google")
async def google_login(request: Request):
    if not settings.google_configured:
        return RedirectResponse("/#admin?error=google-not-configured")
    oauth = _get_oauth()
    return await oauth.google.authorize_redirect(
        request, settings.google_callback_url
    )


@google_router.get("/auth/google/callback")
async def google_callback(request: Request, response: Response):
    if not settings.google_configured:
        return RedirectResponse("/#admin")

    oauth = _get_oauth()
    try:
        token = await oauth.google.authorize_access_token(request)
    except Exception:
        return RedirectResponse("/#admin")

    # authlib returns userinfo automatically for OIDC
    userinfo = token.get("userinfo")
    if not userinfo:
        return RedirectResponse("/#admin")

    user = await handle_google_user(dict(userinfo))

    redirect = RedirectResponse("/#admin")
    token_value = create_session_token(str(user.id))
    redirect.set_cookie(
        key=SESSION_COOKIE,
        value=token_value,
        httponly=True,
        samesite="lax",
        max_age=SESSION_MAX_AGE,
    )
    return redirect
