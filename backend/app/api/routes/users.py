from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.routes.auth import UserPublic, _to_user_public
from app.core.database import get_db
from app.models.record import AuditEvent
from app.models.user import User
from app.services.auth import (
    ROLE_DEPARTMENT_ADMIN,
    hash_password,
    require_roles,
)

router = APIRouter(prefix="/users", tags=["User Administration"])


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=150)
    department: str = Field(..., min_length=2, max_length=150)
    role: Literal["ISSUING_OFFICER", "DEPARTMENT_ADMIN", "AUDITOR"]
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdateRequest(BaseModel):
    role: Optional[Literal["ISSUING_OFFICER", "DEPARTMENT_ADMIN", "AUDITOR"]] = None
    is_active: Optional[bool] = None


@router.get("", response_model=List[UserPublic])
def list_department_users(
    current_user: User = Depends(require_roles(ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> List[UserPublic]:
    """List users strictly within the Department Admin's own department/tenant."""
    users = (
        db.query(User)
        .filter(User.department == current_user.department)
        .order_by(User.created_at.asc())
        .all()
    )
    return [_to_user_public(u) for u in users]


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def create_department_user(
    payload: UserCreateRequest,
    current_user: User = Depends(require_roles(ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> UserPublic:
    """Create a user strictly within the Department Admin's own department/tenant."""
    if payload.department != current_user.department:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant user creation is forbidden.",
        )

    existing = db.query(User).filter(User.username == payload.username.strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists.",
        )

    user = User(
        username=payload.username.strip(),
        full_name=payload.full_name.strip(),
        department=current_user.department,
        role=payload.role,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        AuditEvent(
            event_type="USER_CREATED",
            actor=current_user.username,
            details=f"Created {user.role} account '{user.username}' in {user.department}.",
        )
    )
    db.commit()
    db.refresh(user)
    return _to_user_public(user)


@router.patch("/{user_id}", response_model=UserPublic)
def update_department_user(
    user_id: str,
    payload: UserUpdateRequest,
    current_user: User = Depends(require_roles(ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> UserPublic:
    """Update role or active status of a user within the Department Admin's own tenant."""
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target.department != current_user.department:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-tenant user modification is forbidden.",
        )

    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active

    db.add(
        AuditEvent(
            event_type="USER_UPDATED",
            actor=current_user.username,
            details=f"Updated account '{target.username}' (role={target.role}, active={target.is_active}).",
        )
    )
    db.commit()
    db.refresh(target)
    return _to_user_public(target)
