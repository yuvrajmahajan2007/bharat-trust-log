import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional, Tuple

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import AuthSession, User
from app.services.crypto import sha256_hex

ROLE_ISSUING_OFFICER = "ISSUING_OFFICER"
ROLE_DEPARTMENT_ADMIN = "DEPARTMENT_ADMIN"
ROLE_AUDITOR = "AUDITOR"
VALID_ROLES = {ROLE_ISSUING_OFFICER, ROLE_DEPARTMENT_ADMIN, ROLE_AUDITOR}

SESSION_COOKIE_NAME = "btl_session"

SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def hash_password(password: str) -> str:
    """Hash password with per-user 16-byte random salt using scrypt."""
    salt = os.urandom(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=32,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password against stored scrypt hash in constant time."""
    try:
        algo, n_s, r_s, p_s, salt_hex, dk_hex = stored_hash.split("$")
        if algo != "scrypt":
            return False
        dk = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=32,
        )
        return hmac.compare_digest(dk.hex(), dk_hex)
    except Exception:
        return False


def create_session(db: Session, user: User) -> Tuple[str, AuthSession]:
    """Create a short-lived server-side AuthSession and return (raw_token, session)."""
    settings = get_settings()
    raw_token = secrets.token_urlsafe(32)
    token_hash = sha256_hex(raw_token)
    expires_at = utc_now() + timedelta(minutes=settings.AUTH_SESSION_TTL_MINUTES)

    session = AuthSession(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return raw_token, session


def extract_token_from_request(request: Request) -> Optional[str]:
    """Extract bearer token from Authorization header or HttpOnly session cookie."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        return cookie_token.strip()
    return None


def resolve_session_user(db: Session, raw_token: str) -> Optional[User]:
    """Resolve an active, unexpired, unrevoked session token to its User."""
    token_hash = sha256_hex(raw_token)
    session = (
        db.query(AuthSession)
        .filter(AuthSession.token_hash == token_hash)
        .first()
    )
    if not session or session.revoked_at is not None:
        return None
    if _ensure_utc(session.expires_at) <= utc_now():
        return None
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active:
        return None
    return user


def revoke_session(db: Session, raw_token: str) -> bool:
    """Revoke an active session token."""
    token_hash = sha256_hex(raw_token)
    session = db.query(AuthSession).filter(AuthSession.token_hash == token_hash).first()
    if not session or session.revoked_at is not None:
        return False
    session.revoked_at = utc_now()
    db.commit()
    return True


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """FastAPI dependency enforcing valid authenticated session."""
    raw_token = extract_token_from_request(request)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    user = resolve_session_user(db, raw_token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked session.",
        )
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """FastAPI dependency enforcing least-privilege RBAC (deny by default)."""

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: role '{current_user.role}' is not permitted for this operation.",
            )
        return current_user

    return _dependency
