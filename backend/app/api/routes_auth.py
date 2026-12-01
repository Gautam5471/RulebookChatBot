"""Authentication routes for administrator login and session validation."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.models.db_models import AdminUser
from app.schemas.auth import AdminProfile, LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def admin_login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate an administrator and issue a signed JWT access token."""
    username = payload.username.strip()
    admin = db.query(AdminUser).filter(AdminUser.username == username).first()
    if not admin or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator username or password.",
        )

    token, expires_in = create_access_token(subject=admin.username, role="admin")
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        username=admin.username,
        role="admin",
    )


@router.get("/me", response_model=AdminProfile)
def get_admin_profile(admin: AdminUser = Depends(get_current_admin)):
    """Return current authenticated administrator profile."""
    return AdminProfile(username=admin.username, role="admin")
