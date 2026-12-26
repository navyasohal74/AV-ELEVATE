"""Authentication API endpoints: login, current user (/me), and logout."""

from collections import defaultdict, deque
import time
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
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
from app.schemas.hr_management import (
    ActivateAccountRequest,
    ActivationCompleteResponse,
    ActivationVerifyResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
)
from app.services import employee_lifecycle_service as lifecycle_svc
from app.services.audit_service import record_security_event

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Lightweight single-worker sliding-window rate limiter (use Redis/gateway in multi-worker prod)
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def _check_auth_rate_limit(request: Request, bucket_prefix: str) -> None:
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    client_ip = request.client.host if request.client else "unknown"
    key = f"{bucket_prefix}:{client_ip}"
    now = time.monotonic()
    q = _RATE_BUCKETS[key]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= max(5, settings.auth_rate_limit_per_minute):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication requests. Please wait a minute and try again.",
        )
    q.append(now)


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
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate using email & Argon2id-verified password and issue a revocable JWT."""
    _check_auth_rate_limit(request, "login")
    email_norm = body.email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email_norm))

    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active or user.account_status in ("deactivated", "archived"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account is not active. Please complete activation or contact HR.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_in = create_access_token(
        user_id=user.id,
        role=user.role.value,
        email=user.email,
        token_version=user.token_version,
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
def logout(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    """Revoke existing JWT sessions server-side via token_version increment."""
    current_user.token_version += 1
    record_security_event(
        db,
        event_type="logout_revoked",
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        target_user_id=current_user.id,
    )
    db.commit()
    return LogoutResponse(
        status="ok",
        message="Signed out and session revoked successfully.",
    )


@router.post("/password-reset/request")
def request_password_reset(
    body: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    _check_auth_rate_limit(request, "reset")
    return lifecycle_svc.request_password_reset(db, body.email)


@router.get("/password-reset/verify")
def verify_password_reset(
    token: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
):
    return lifecycle_svc.verify_password_reset_token(db, token)


@router.post("/password-reset/confirm")
def confirm_password_reset(
    body: PasswordResetConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    _check_auth_rate_limit(request, "reset_confirm")
    return lifecycle_svc.confirm_password_reset(
        db,
        raw_token=body.token,
        password=body.password,
        confirm_password=body.confirm_password,
    )


@router.get("/activate/verify", response_model=ActivationVerifyResponse)
def verify_invite_token(
    token: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
) -> ActivationVerifyResponse:
    """Token-gated verification endpoint for HR-invited account activation (no public signup)."""
    return ActivationVerifyResponse(**lifecycle_svc.verify_activation_token(db, token))


@router.post("/activate", response_model=ActivationCompleteResponse)
def activate_account(
    body: ActivateAccountRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ActivationCompleteResponse:
    """Consume a valid one-time activation token, hash password with Argon2id, and activate user."""
    _check_auth_rate_limit(request, "activate")
    return ActivationCompleteResponse(
        **lifecycle_svc.activate_account_with_token(
            db,
            raw_token=body.token,
            password=body.password,
            confirm_password=body.confirm_password,
        )
    )
