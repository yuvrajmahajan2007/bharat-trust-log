from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.record import AuditEvent
from app.models.user import User
from app.services.auth import (
    SESSION_COOKIE_NAME,
    create_session,
    extract_token_from_request,
    get_current_user,
    revoke_session,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=6, max_length=128)


class UserPublic(BaseModel):
    id: str
    username: str
    full_name: str
    department: str
    role: str
    is_active: bool
    created_at: datetime


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: UserPublic


def _to_user_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        department=user.department,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _cookie_security_attrs(request: Request) -> tuple[str, bool]:
    """Use SameSite=None; Secure on HTTPS/non-local deployments; Lax on local HTTP."""
    settings = get_settings()
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    is_https = (
        request.url.scheme == "https"
        or forwarded_proto == "https"
        or settings.APP_ENV.strip().lower() not in {"development", "dev", "local", "test"}
    )
    if is_https:
        return "none", True
    return "lax", False


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:
    """Authenticate user credentials and issue a short-lived session token + HttpOnly cookie."""
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        db.add(
            AuditEvent(
                event_type="AUTH_LOGIN_FAILED",
                actor=payload.username.strip(),
                details="Failed login attempt (invalid credentials or inactive account).",
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    raw_token, session = create_session(db, user)
    db.add(
        AuditEvent(
            event_type="AUTH_LOGIN_SUCCESS",
            actor=user.username,
            details=f"Authenticated {user.role} for {user.department}.",
        )
    )
    db.commit()

    cookie_samesite, cookie_secure = _cookie_security_attrs(request)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite=cookie_samesite,
        secure=cookie_secure,
        max_age=1800,
    )
    return LoginResponse(
        access_token=raw_token,
        expires_at=session.expires_at,
        user=_to_user_public(user),
    )


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Revoke current session token and clear session cookie."""
    raw_token = extract_token_from_request(request)
    if raw_token:
        revoke_session(db, raw_token)
    db.add(
        AuditEvent(
            event_type="AUTH_LOGOUT",
            actor=current_user.username,
            details=f"Logged out {current_user.role}.",
        )
    )
    db.commit()
    cookie_samesite, cookie_secure = _cookie_security_attrs(request)
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite=cookie_samesite,
        secure=cookie_secure,
    )
    return {"status": "logged_out"}


@router.get("/me", response_model=UserPublic)
def get_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    """Return the currently authenticated user's profile."""
    return _to_user_public(current_user)
