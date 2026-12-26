"""Authentication API endpoints: login, current user (/me), and logout."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, verify_password
from app.db.database import get_db
from app.models import OnboardingProfile, User, UserRole
from app.schemas.auth import (
    AuthenticatedUserResponse,
    LoginRequest,
    LogoutResponse,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_auth_user(db: Session, user: User) -> AuthenticatedUserResponse:
    emp_progress: int | None = None
    emp_phase: str | None = None
    if user.role == UserRole.EMPLOYEE and user.onboarding_profile:
        emp_progress = user.onboarding_profile.progress_percent
        emp_phase = user.onboarding_profile.current_phase.value

    managed_count = (
        db.scalar(
            select(func.count(OnboardingProfile.id)).where(
                OnboardingProfile.manager_id == user.id
            )
        )
        or 0
    )

    return AuthenticatedUserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role.value,
        designation=user.designation,
        department=user.department.name if user.department else "",
        employee_progress_percent=emp_progress,
        employee_phase=emp_phase,
        managed_employees_count=managed_count,
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate using email & Argon2id-verified password and issue a JWT."""
    email_norm = body.email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email_norm))

    if not user or not user.is_active or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_in = create_access_token(
        user_id=user.id,
        role=user.role.value,
        email=user.email,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=_serialize_auth_user(db, user),
    )


@router.get("/me", response_model=AuthenticatedUserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthenticatedUserResponse:
    """Return the authenticated user's profile derived from their verified JWT."""
    return _serialize_auth_user(db, current_user)


@router.post("/logout", response_model=LogoutResponse)
def logout(_current_user: User = Depends(get_current_user)) -> LogoutResponse:
    """Acknowledge client logout; client clears JWT from sessionStorage."""
    return LogoutResponse(
        status="ok",
        message="Signed out successfully. Please clear your client session token.",
    )
