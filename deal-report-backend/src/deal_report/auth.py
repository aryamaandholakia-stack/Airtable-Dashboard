"""Google OAuth + role check.

Sessions are stored in signed cookies via Starlette's SessionMiddleware. The
session payload is just `{"email": "..."}`; the role is recomputed on every
request from the writer-email allow-list, so re-deploying with a new env var
takes effect immediately without forcing users to re-login.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException, Request, status

from .config import Settings, get_settings


@dataclass
class CurrentUser:
    email: str
    role: str  # "viewer" | "writer"


def _domain_of(email: str) -> str:
    return email.rsplit("@", 1)[-1].lower() if "@" in email else ""


def role_for(email: str, settings: Settings | None = None) -> str:
    s = settings or get_settings()
    return "writer" if email.lower() in s.writer_email_set else "viewer"


def domain_allowed(email: str, settings: Settings | None = None) -> bool:
    s = settings or get_settings()
    return _domain_of(email) == s.allowed_domain.lower()


def current_user(request: Request) -> CurrentUser:
    """FastAPI dependency. Raises 401 if not signed in."""
    email = request.session.get("email") if hasattr(request, "session") else None
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="not authenticated")
    return CurrentUser(email=email, role=role_for(email))


def require_writer(user: CurrentUser) -> CurrentUser:
    """Use as a sub-dependency from current_user. 403 (not 401) on insufficient role."""
    if user.role != "writer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="writer role required",
        )
    return user
