"""Google OAuth login flow."""

from __future__ import annotations

from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import RedirectResponse

from ..auth import CurrentUser, current_user, domain_allowed, role_for
from ..config import get_settings

router = APIRouter()
oauth = OAuth()
oauth.register(
    name="google",
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)


@router.get("/auth/login")
async def login(request: Request, redirect: str | None = None):
    settings = get_settings()
    oauth.google.client_id = settings.google_oauth_client_id
    oauth.google.client_secret = settings.google_oauth_client_secret
    request.session["post_login_redirect"] = redirect or settings.frontend_origin
    return await oauth.google.authorize_redirect(
        request,
        redirect_uri=str(request.url_for("auth_callback")),
    )


@router.get("/auth/callback", name="auth_callback")
async def callback(request: Request):
    settings = get_settings()
    oauth.google.client_id = settings.google_oauth_client_id
    oauth.google.client_secret = settings.google_oauth_client_secret
    token = await oauth.google.authorize_access_token(request)
    userinfo = token.get("userinfo") or await oauth.google.parse_id_token(request, token)
    email = (userinfo.get("email") or "").lower()
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing email claim")
    if not domain_allowed(email, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"only @{settings.allowed_domain} accounts allowed",
        )
    request.session["email"] = email
    target = request.session.pop("post_login_redirect", None) or settings.frontend_origin
    return RedirectResponse(url=target)


@router.post("/auth/logout")
async def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@router.get("/api/me")
async def me(request: Request):
    email = request.session.get("email") if hasattr(request, "session") else None
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not authenticated")
    user = CurrentUser(email=email, role=role_for(email))
    return {"email": user.email, "role": user.role}


# Used by FastAPI's Depends() in other routers
__all__ = ["router", "current_user"]
