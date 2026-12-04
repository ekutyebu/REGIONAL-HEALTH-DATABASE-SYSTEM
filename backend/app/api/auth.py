import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.security import create_access_token, hash_password, verify_password
from app.models.core import Role, User, UserSession
from app.models.sync_audit import AuditLog
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    TokenResponse,
    UserCreateRequest,
    UserProfile,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_profile(user: User) -> UserProfile:
    return UserProfile(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "Unknown",
        permissions=[p.code for p in (user.role.permissions if user.role else [])],
        hospital_id=user.hospital_id,
        hospital_name=user.hospital.name if user.hospital else None,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        db.add(
            AuditLog(
                action="auth.login_failed",
                entity_type="user",
                entity_id=payload.username,
                ip_address=request.client.host if request.client else None,
            )
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    jti = str(uuid.uuid4())
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        {
            "sub": str(user.id),
            "username": user.username,
            "role": user.role.name if user.role else None,
            "jti": jti,
        }
    )

    db.add(
        UserSession(
            user_id=user.id,
            token_jti=jti,
            last_activity_at=now,
            expires_at=expires_at,
        )
    )
    user.last_login_at = now
    user.last_activity_at = now
    db.add(
        AuditLog(
            user_id=user.id,
            hospital_id=user.hospital_id,
            action="auth.login_success",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_to_user_profile(user),
    )


@router.post("/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jti = getattr(request.state, "token_jti", None)
    if jti:
        session = db.query(UserSession).filter(UserSession.token_jti == jti).first()
        if session:
            session.is_revoked = True
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="auth.logout",
            entity_type="user",
            entity_id=str(current_user.id),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserProfile)
def me(current_user: User = Depends(get_current_user)):
    return _to_user_profile(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    current_user.password_hash = hash_password(payload.new_password)
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="auth.password_changed",
            entity_type="user",
            entity_id=str(current_user.id),
        )
    )
    db.commit()
    return {"message": "Password updated successfully"}


@router.get("/users", response_model=list[UserProfile])
def list_users(
    _: User = Depends(require_roles("Super Administrator", "Regional Administrator", "Hospital Administrator")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.full_name.asc()).all()
    return [_to_user_profile(u) for u in users]


@router.post("/users", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    current_user: User = Depends(require_roles("Super Administrator", "Regional Administrator", "Hospital Administrator")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter((User.username == payload.username) | (User.email == payload.email)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email already exists")

    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role name")

    new_user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role_id=role.id,
        hospital_id=payload.hospital_id,
        is_active=True,
    )
    db.add(new_user)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="auth.user_created",
            entity_type="user",
            entity_id=str(new_user.id),
            details={"username": new_user.username, "role": role.name},
        )
    )
    db.commit()
    db.refresh(new_user)
    return _to_user_profile(new_user)


@router.patch("/users/{user_id}/toggle-active", response_model=UserProfile)
def toggle_user_active(
    user_id: uuid.UUID,
    current_user: User = Depends(require_roles("Super Administrator", "Regional Administrator", "Hospital Administrator")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account")
    user.is_active = not user.is_active
    db.add(
        AuditLog(
            user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            action="auth.user_status_toggled",
            entity_type="user",
            entity_id=str(user.id),
            details={"is_active": user.is_active},
        )
    )
    db.commit()
    db.refresh(user)
    return _to_user_profile(user)
