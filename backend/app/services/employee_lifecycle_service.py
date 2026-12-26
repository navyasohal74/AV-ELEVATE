"""HR-only Employee Lifecycle Management & Secure Account Activation Service.

Reuses existing Phase 2 onboarding task blueprint (`BASE_TASK_BLUEPRINT`) and
Phase 6 nudge evaluation (`evaluate_profile_nudges`).
Zero duplicate onboarding engines. Zero raw activation tokens persisted or logged.
"""

import hashlib
import logging
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.seed_phase2 import BASE_TASK_BLUEPRINT
from app.models import (
    ActivationToken,
    Department,
    DocumentStatus,
    HealthIndicator,
    IntroductionRequest,
    LearningProgress,
    Milestone,
    OnboardingDocument,
    OnboardingPhase,
    OnboardingProfile,
    OnboardingTask,
    OwnerType,
    PasswordResetToken,
    PolicyResource,
    SecurityAuditLog,
    TaskStatus,
    User,
    UserRole,
)
from app.services import employee_service as emp_svc
from app.services.audit_service import record_security_event
from app.services.email_service import (
    is_email_configured,
    send_activation_email,
    send_password_reset_email,
)
from app.services.nudge_engine import evaluate_profile_nudges

logger = logging.getLogger("avelevate.lifecycle")

_DOC_TEMPLATES = [
    ("Signed Offer Letter", "offer", "Counter-signed employment offer letter confirming role and joining date."),
    ("Government Photo ID (Passport / Aadhaar)", "identity", "Valid government-issued photo identification for verification."),
    ("Tax & Payroll Declaration (PAN / Form)", "tax", "PAN card copy and bank details required for monthly salary processing."),
    ("Signed NDA & Code of Conduct", "compliance", "Confidentiality agreement and acceptable use acknowledgement."),
    ("Previous Employment / Experience Letter", "employment", "Relieving or experience letter from prior employer (if applicable)."),
]

_MILESTONE_TEMPLATES = [
    ("Pre-Joining Readiness", OnboardingPhase.PRE_JOINING, 0),
    ("Day 15 Orientation Check-in", OnboardingPhase.DAY_1_30, 15),
    ("Go-live Readiness & Day 30 Review", OnboardingPhase.DAY_1_30, 30),
    ("Day 60 Role Alignment", OnboardingPhase.DAY_30_90, 60),
    ("90-Day Milestone Review", OnboardingPhase.DAY_30_90, 90),
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def hash_activation_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _derive_phase(start_dt: date) -> OnboardingPhase:
    days_elapsed = (date.today() - start_dt).days
    if days_elapsed < 0:
        return OnboardingPhase.PRE_JOINING
    if days_elapsed <= 30:
        return OnboardingPhase.DAY_1_30
    return OnboardingPhase.DAY_30_90


def get_management_meta(db: Session) -> dict[str, Any]:
    settings = get_settings()
    depts = db.scalars(select(Department).order_by(Department.name)).all()
    all_users = db.scalars(select(User).order_by(User.full_name)).all()

    managers = [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "designation": u.designation,
            "department": u.department.name if u.department else "",
            "role": u.role.value,
        }
        for u in all_users
        if u.role in (UserRole.MANAGER, UserRole.HR) and u.is_active
    ]
    buddies = [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "designation": u.designation,
            "department": u.department.name if u.department else "",
            "role": u.role.value,
        }
        for u in all_users
        if u.account_status not in ("deactivated", "archived")
    ]
    return {
        "departments": [{"id": d.id, "name": d.name} for d in depts],
        "managers": managers,
        "buddies": buddies,
        "email_delivery_configured": is_email_configured(),
        "environment": settings.app_env,
        "allowed_work_email_domains": settings.allowed_email_domain_list,
    }


def _generate_onboarding_for_profile(
    db: Session,
    *,
    profile: OnboardingProfile,
    employee: User,
    department_name: str,
    hr_actor_id: int,
) -> dict[str, int]:
    """Idempotently generate 3-phase tasks, milestones, docs, intro & learning assignments."""
    start_dt = profile.start_date
    tasks_created = 0
    milestones_created = 0
    docs_created = 0
    resources_assigned = 0

    existing_tasks = db.scalars(
        select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)
    ).all()
    if not existing_tasks:
        created_tasks: list[OnboardingTask] = []
        for idx, (phase, title, desc, cat, owner_type, editable, offset_days, why, dep_idx) in enumerate(
            BASE_TASK_BLUEPRINT
        ):
            responsible_id = employee.id
            if owner_type == OwnerType.MANAGER and profile.manager_id:
                responsible_id = profile.manager_id
            elif owner_type == OwnerType.HR:
                responsible_id = hr_actor_id

            dep_id = created_tasks[dep_idx].id if dep_idx is not None else None
            task = OnboardingTask(
                profile_id=profile.id,
                title=title,
                description=desc,
                phase=phase,
                category=cat,
                status=TaskStatus.PENDING,
                owner_type=owner_type,
                responsible_user_id=responsible_id,
                is_mandatory=True,
                employee_editable=editable,
                why_it_matters=why,
                depends_on_task_id=dep_id,
                sort_order=idx,
                due_date=start_dt + timedelta(days=offset_days),
                completed_at=None,
            )
            db.add(task)
            db.flush()
            created_tasks.append(task)
        tasks_created = len(created_tasks)

    existing_ms = db.scalars(select(Milestone).where(Milestone.profile_id == profile.id)).all()
    if not existing_ms:
        for title, phase, target_day in _MILESTONE_TEMPLATES:
            db.add(
                Milestone(
                    profile_id=profile.id,
                    title=title,
                    phase=phase,
                    target_day=target_day,
                    due_date=start_dt + timedelta(days=target_day),
                    status=TaskStatus.PENDING,
                )
            )
        milestones_created = len(_MILESTONE_TEMPLATES)

    existing_docs = db.scalars(
        select(OnboardingDocument).where(OnboardingDocument.profile_id == profile.id)
    ).all()
    if not existing_docs:
        for title, doc_type, desc in _DOC_TEMPLATES:
            db.add(
                OnboardingDocument(
                    profile_id=profile.id,
                    title=title,
                    doc_type=doc_type,
                    description=desc,
                    is_required=True,
                    status=DocumentStatus.PENDING,
                )
            )
        docs_created = len(_DOC_TEMPLATES)

    # Assign org-wide and department-matching approved learning resources (not_started)
    approved_resources = db.scalars(
        select(PolicyResource).where(PolicyResource.is_approved.is_(True))
    ).all()
    existing_lp = {
        lp.resource_id
        for lp in db.scalars(
            select(LearningProgress).where(LearningProgress.user_id == employee.id)
        ).all()
    }
    for res in approved_resources:
        if res.department_scope and res.department_scope != department_name:
            continue
        if res.id in existing_lp:
            continue
        db.add(
            LearningProgress(
                user_id=employee.id,
                resource_id=res.id,
                status="not_started",
            )
        )
        resources_assigned += 1

    # Buddy welcome introduction request if assigned
    if profile.buddy_id:
        buddy = db.get(User, profile.buddy_id)
        existing_intro = db.scalar(
            select(IntroductionRequest).where(
                IntroductionRequest.profile_id == profile.id,
                IntroductionRequest.relation_type == "buddy",
            )
        )
        if buddy and not existing_intro:
            db.add(
                IntroductionRequest(
                    profile_id=profile.id,
                    contact_name=buddy.full_name,
                    contact_role=buddy.designation,
                    contact_email=buddy.email,
                    relation_type="buddy",
                    preferred_date=start_dt + timedelta(days=2),
                    note="Initial welcome coffee chat and onboarding orientation.",
                    status="scheduled",
                )
            )

    db.flush()
    emp_svc.recalculate_profile_progress(db, profile)
    return {
        "tasks_created": tasks_created,
        "milestones_created": milestones_created,
        "documents_created": docs_created,
        "resources_assigned": resources_assigned,
    }


def _issue_activation_token(
    db: Session,
    *,
    employee: User,
    actor_hr: User,
) -> dict[str, Any]:
    """Revoke prior unused tokens, store only SHA-256 hash of a new CSPRNG token."""
    settings = get_settings()
    now = _utcnow()

    # Revoke any previously issued unused tokens for this user
    prior_tokens = db.scalars(
        select(ActivationToken).where(
            ActivationToken.user_id == employee.id,
            ActivationToken.used_at.is_(None),
            ActivationToken.revoked_at.is_(None),
        )
    ).all()
    for pt in prior_tokens:
        pt.revoked_at = now

    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_activation_token(raw_token)
    expires_at = now + timedelta(hours=max(1, settings.activation_token_expire_hours))

    tok_rec = ActivationToken(
        user_id=employee.id,
        token_hash=token_hash,
        expires_at=expires_at,
        created_by_id=actor_hr.id,
    )
    db.add(tok_rec)
    db.flush()

    base_url = settings.frontend_base_url.rstrip("/")
    activation_url = f"{base_url}/activate?token={raw_token}"

    email_result = send_activation_email(
        recipient_email=employee.email,
        recipient_name=employee.full_name,
        activation_url=activation_url,
        expires_hours=settings.activation_token_expire_hours,
    )

    attempt_now = _utcnow()
    tok_rec.delivery_status = email_result.get("status", "FAILED")
    tok_rec.delivery_attempts = int(email_result.get("attempts", 0))
    tok_rec.delivery_error = email_result.get("error")
    tok_rec.last_delivery_at = attempt_now
    if email_result.get("sent"):
        tok_rec.sent_at = attempt_now
    db.flush()

    is_dev_mode = settings.app_env.lower() != "production"
    # Never expose raw tokens in production or when SMTP succeeded.
    expose_dev_link = bool(is_dev_mode and not email_result["sent"])

    return {
        "expires_at": expires_at.isoformat(),
        "email_delivery": email_result,
        "dev_activation_url": activation_url if expose_dev_link else None,
        "dev_notice": (
            "Development mode only: email delivery did not complete, so no email was sent. "
            "Share this one-time activation link manually with the new joiner."
            if expose_dev_link
            else None
        ),
    }


def list_managed_employees(
    db: Session,
    *,
    search: str | None = None,
    department: str | None = None,
    phase: str | None = None,
    account_status: str | None = None,
) -> list[dict[str, Any]]:
    profiles = db.scalars(select(OnboardingProfile).order_by(OnboardingProfile.id.desc())).all()
    rows: list[dict[str, Any]] = []
    for p in profiles:
        emp = p.employee
        dept_name = emp.department.name if emp.department else ""
        row = {
            "employee_id": emp.id,
            "profile_id": p.id,
            "full_name": emp.full_name,
            "email": emp.email,
            "department_id": emp.department_id,
            "department": dept_name,
            "designation": emp.designation,
            "manager_id": p.manager_id,
            "manager_name": p.manager.full_name if p.manager else "Unassigned",
            "buddy_id": p.buddy_id,
            "buddy_name": p.buddy.full_name if p.buddy else "Unassigned",
            "start_date": p.start_date.isoformat() if p.start_date else None,
            "target_90_day_date": p.target_90_day_date.isoformat() if p.target_90_day_date else None,
            "progress_percent": p.progress_percent,
            "current_phase": p.current_phase.value,
            "current_phase_label": emp_svc.PHASE_META[p.current_phase][0],
            "health_status": p.health_status.value,
            "account_status": emp.account_status,
            "is_active": emp.is_active,
            "created_at": emp.created_at.isoformat() if emp.created_at else None,
        }
        if search:
            q = search.lower().strip()
            if q not in f"{row['full_name']} {row['email']} {row['designation']} {dept_name} {row['manager_name']}".lower():
                continue
        if department and department != "all" and dept_name != department:
            continue
        if phase and phase != "all" and row["current_phase"] != phase:
            continue
        if account_status == "not_archived":
            if row["account_status"] == "archived":
                continue
        elif account_status and account_status != "all" and row["account_status"] != account_status:
            continue
        rows.append(row)
    return rows


_PERSONAL_EMAIL_DOMAINS = {
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "yahoo.in",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "me.com",
    "proton.me",
    "protonmail.com",
}


def _validate_work_email_policy(email_norm: str) -> None:
    """Enforce configurable ALLOWED_WORK_EMAIL_DOMAINS and block .local / personal domains in production."""
    settings = get_settings()
    if "@" not in email_norm:
        raise HTTPException(status_code=400, detail="Invalid work email format.")
    domain = email_norm.split("@", 1)[1].lower()
    allowed = settings.allowed_email_domain_list
    if allowed:
        if domain not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email domain '{domain}' is not authorised. Approved work domains: {', '.join(allowed)}.",
            )
        return
    if settings.app_env.lower() == "production":
        if domain.endswith(".local"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="'.local' email addresses are restricted to development/demo environments.",
            )
        if domain in _PERSONAL_EMAIL_DOMAINS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Personal email domain '{domain}' is not permitted in production unless explicitly listed in ALLOWED_WORK_EMAIL_DOMAINS.",
            )


def create_employee_with_onboarding(
    db: Session,
    *,
    actor_hr: User,
    payload: dict[str, Any],
) -> dict[str, Any]:
    email_norm = payload["email"].strip().lower()
    _validate_work_email_policy(email_norm)
    full_name = payload["full_name"].strip()
    designation = payload["designation"].strip()

    existing_user = db.scalar(select(User).where(func.lower(User.email) == email_norm))
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account with email '{email_norm}' already exists.",
        )

    dept = db.get(Department, payload["department_id"])
    if not dept:
        raise HTTPException(status_code=404, detail="Selected department not found.")

    manager = db.get(User, payload["manager_id"])
    if not manager or not manager.is_active:
        raise HTTPException(status_code=404, detail="Selected reporting manager not found or inactive.")
    if manager.role not in (UserRole.MANAGER, UserRole.HR):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reporting manager must hold a Manager or HR role.",
        )

    buddy_id = payload.get("buddy_id")
    if buddy_id is not None:
        buddy = db.get(User, buddy_id)
        if not buddy or buddy.account_status in ("deactivated", "archived"):
            raise HTTPException(status_code=404, detail="Selected onboarding buddy not found or inactive.")

    start_dt: date = payload["start_date"]
    target_dt = start_dt + timedelta(days=90)
    phase = _derive_phase(start_dt)

    try:
        employee = User(
            full_name=full_name,
            email=email_norm,
            hashed_password=None,
            role=UserRole.EMPLOYEE,  # Strictly enforced server-side
            designation=designation,
            department_id=dept.id,
            is_active=False,
            account_status="pending_activation",
            created_by_id=actor_hr.id,  # Strictly derived from verified JWT
        )
        db.add(employee)
        db.flush()

        profile = OnboardingProfile(
            employee_id=employee.id,
            manager_id=manager.id,
            buddy_id=buddy_id,
            current_phase=phase,
            progress_percent=0,
            start_date=start_dt,
            target_90_day_date=target_dt,
            scenario_summary=f"Created by HR ({actor_hr.full_name}); awaiting account activation.",
            health_status=HealthIndicator.ON_TRACK,
            manager_feedback_pending=False,
        )
        db.add(profile)
        db.flush()

        gen_summary = _generate_onboarding_for_profile(
            db,
            profile=profile,
            employee=employee,
            department_name=dept.name,
            hr_actor_id=actor_hr.id,
        )

        invite = _issue_activation_token(db, employee=employee, actor_hr=actor_hr)
        record_security_event(
            db,
            event_type="employee_created",
            actor_user_id=actor_hr.id,
            actor_role=actor_hr.role.value,
            target_user_id=employee.id,
            details={"email_domain": email_norm.split("@")[-1], "department": dept.name, "designation": designation},
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        logger.error("lifecycle.create_failed error_type=%s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Failed to create employee record.") from exc

    # Evaluate nudges as a system trigger so auto-detected rules aren't misclassified as human actions
    evaluate_profile_nudges(db, profile.id, actor_user_id=None, trigger="employee_created")

    detail = get_employee_lifecycle_detail(db, employee.id)
    return {
        "employee": detail,
        "onboarding_generated": gen_summary,
        "activation": invite,
    }


def get_employee_lifecycle_detail(db: Session, employee_id: int) -> dict[str, Any]:
    profile = db.scalar(
        select(OnboardingProfile).where(OnboardingProfile.employee_id == employee_id)
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Employee onboarding profile not found.")
    emp = profile.employee
    tasks = emp_svc.get_tasks_for_profile(db, profile)
    milestones = emp_svc.get_milestones_for_profile(db, profile)
    completed = [t for t in tasks if t["status"] == "completed"]
    pending = [t for t in tasks if t["status"] != "completed"]

    latest_invite = db.scalar(
        select(ActivationToken)
        .where(ActivationToken.user_id == emp.id)
        .order_by(ActivationToken.created_at.desc())
    )
    active_invite = db.scalar(
        select(ActivationToken)
        .where(
            ActivationToken.user_id == emp.id,
            ActivationToken.used_at.is_(None),
            ActivationToken.revoked_at.is_(None),
        )
        .order_by(ActivationToken.created_at.desc())
    )
    creator_name = None
    if emp.created_by_id:
        creator = db.get(User, emp.created_by_id)
        creator_name = creator.full_name if creator else None
    archived_by_name = None
    if emp.archived_by_id:
        arch = db.get(User, emp.archived_by_id)
        archived_by_name = arch.full_name if arch else None

    return {
        "employee_id": emp.id,
        "profile_id": profile.id,
        "full_name": emp.full_name,
        "email": emp.email,
        "role": emp.role.value,
        "department_id": emp.department_id,
        "department": emp.department.name if emp.department else "",
        "designation": emp.designation,
        "manager_id": profile.manager_id,
        "manager": emp_svc.serialize_contact(profile.manager, "manager"),
        "buddy_id": profile.buddy_id,
        "buddy": emp_svc.serialize_contact(profile.buddy, "buddy"),
        "start_date": profile.start_date.isoformat() if profile.start_date else None,
        "target_90_day_date": profile.target_90_day_date.isoformat() if profile.target_90_day_date else None,
        "current_phase": profile.current_phase.value,
        "current_phase_label": emp_svc.PHASE_META[profile.current_phase][0],
        "progress_percent": profile.progress_percent,
        "health_status": profile.health_status.value,
        "account_status": emp.account_status,
        "is_active": emp.is_active,
        "activated_at": emp.activated_at.isoformat() if emp.activated_at else None,
        "archived_at": emp.archived_at.isoformat() if emp.archived_at else None,
        "archived_by_name": archived_by_name,
        "archive_reason": emp.archive_reason,
        "created_by_name": creator_name,
        "created_at": emp.created_at.isoformat() if emp.created_at else None,
        "pending_invite_expires_at": active_invite.expires_at.isoformat() if active_invite else None,
        "latest_invite": (
            {
                "delivery_status": latest_invite.delivery_status,
                "delivery_attempts": latest_invite.delivery_attempts,
                "delivery_error": latest_invite.delivery_error,
                "last_delivery_at": latest_invite.last_delivery_at.isoformat() if latest_invite.last_delivery_at else None,
                "sent_at": latest_invite.sent_at.isoformat() if latest_invite.sent_at else None,
                "expires_at": latest_invite.expires_at.isoformat() if latest_invite.expires_at else None,
                "used_at": latest_invite.used_at.isoformat() if latest_invite.used_at else None,
                "revoked_at": latest_invite.revoked_at.isoformat() if latest_invite.revoked_at else None,
            }
            if latest_invite
            else None
        ),
        "completed_tasks": completed,
        "pending_tasks": pending,
        "milestones": milestones,
    }


def update_employee_profile(
    db: Session,
    *,
    employee_id: int,
    payload: dict[str, Any],
    actor_hr: User | None = None,
) -> dict[str, Any]:
    profile = db.scalar(
        select(OnboardingProfile).where(OnboardingProfile.employee_id == employee_id)
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Employee onboarding profile not found.")
    emp = profile.employee

    if "full_name" in payload and payload["full_name"] is not None:
        emp.full_name = payload["full_name"].strip()
    if "designation" in payload and payload["designation"] is not None:
        emp.designation = payload["designation"].strip()
    if "department_id" in payload and payload["department_id"] is not None:
        dept = db.get(Department, payload["department_id"])
        if not dept:
            raise HTTPException(status_code=404, detail="Selected department not found.")
        emp.department_id = dept.id
    if "start_date" in payload and payload["start_date"] is not None:
        profile.start_date = payload["start_date"]
        profile.target_90_day_date = payload["start_date"] + timedelta(days=90)
        profile.current_phase = _derive_phase(payload["start_date"])
    if "manager_id" in payload and payload["manager_id"] is not None:
        if payload["manager_id"] == emp.id:
            raise HTTPException(status_code=400, detail="An employee cannot be their own manager.")
        mgr = db.get(User, payload["manager_id"])
        if not mgr or mgr.role not in (UserRole.MANAGER, UserRole.HR):
            raise HTTPException(status_code=400, detail="Invalid reporting manager selected.")
        profile.manager_id = mgr.id
    if "buddy_id" in payload:
        if payload["buddy_id"] is None:
            profile.buddy_id = None
        else:
            if payload["buddy_id"] == emp.id:
                raise HTTPException(status_code=400, detail="An employee cannot be their own buddy.")
            buddy = db.get(User, payload["buddy_id"])
            if not buddy:
                raise HTTPException(status_code=404, detail="Selected buddy not found.")
            profile.buddy_id = buddy.id
    if "is_active" in payload and payload["is_active"] is not None:
        if not payload["is_active"]:
            emp.is_active = False
            emp.account_status = "deactivated"
            emp.token_version += 1  # Immediately revoke all active JWT sessions
            now = _utcnow()
            prior = db.scalars(
                select(ActivationToken).where(
                    ActivationToken.user_id == emp.id,
                    ActivationToken.used_at.is_(None),
                    ActivationToken.revoked_at.is_(None),
                )
            ).all()
            for pt in prior:
                pt.revoked_at = now
            record_security_event(
                db,
                event_type="account_deactivated",
                actor_user_id=actor_hr.id if actor_hr else None,
                actor_role=actor_hr.role.value if actor_hr else "system",
                target_user_id=emp.id,
                details={"sessions_revoked": True},
            )
        else:
            if not emp.hashed_password:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot activate account before the employee sets a password via activation invite.",
                )
            emp.is_active = True
            emp.account_status = "active"
            record_security_event(
                db,
                event_type="account_reactivated",
                actor_user_id=actor_hr.id if actor_hr else None,
                actor_role=actor_hr.role.value if actor_hr else "system",
                target_user_id=emp.id,
            )

    record_security_event(
        db,
        event_type="employee_updated",
        actor_user_id=actor_hr.id if actor_hr else None,
        actor_role=actor_hr.role.value if actor_hr else "system",
        target_user_id=emp.id,
        details={"updated_fields": sorted(k for k in payload.keys() if k != "is_active")},
    )
    db.commit()
    return get_employee_lifecycle_detail(db, employee_id)


def reissue_activation_invite(
    db: Session,
    *,
    actor_hr: User,
    employee_id: int,
) -> dict[str, Any]:
    emp = db.get(User, employee_id)
    if not emp or emp.role != UserRole.EMPLOYEE:
        raise HTTPException(status_code=404, detail="Employee account not found.")
    if emp.account_status == "archived":
        raise HTTPException(status_code=400, detail="Cannot send an invitation to an archived employee. Restore the account first.")
    if emp.account_status == "active" and emp.hashed_password:
        raise HTTPException(status_code=400, detail="This employee account is already active.")

    emp.is_active = False
    emp.account_status = "pending_activation"
    invite = _issue_activation_token(db, employee=emp, actor_hr=actor_hr)
    record_security_event(
        db,
        event_type="activation_invite_reissued",
        actor_user_id=actor_hr.id,
        actor_role=actor_hr.role.value,
        target_user_id=emp.id,
    )
    db.commit()
    return invite


def verify_activation_token(db: Session, raw_token: str) -> dict[str, Any]:
    if not raw_token or len(raw_token) < 16:
        return {"valid": False, "message": "Invalid activation link."}
    token_hash = hash_activation_token(raw_token)
    rec = db.scalar(select(ActivationToken).where(ActivationToken.token_hash == token_hash))
    if not rec:
        return {"valid": False, "message": "Activation link is invalid or not recognised."}
    if rec.used_at is not None:
        return {"valid": False, "message": "This activation link has already been used."}
    if rec.revoked_at is not None:
        return {"valid": False, "message": "This activation link is no longer valid. Contact HR for a new invite."}
    exp = _as_utc(rec.expires_at)
    if not exp or exp <= _utcnow():
        return {"valid": False, "message": "This activation link has expired. Contact HR for a new invite."}

    user = rec.user
    if not user or user.account_status in ("deactivated", "archived"):
        return {"valid": False, "message": "This account is deactivated or archived."}

    return {
        "valid": True,
        "employee_name": user.full_name,
        "email": user.email,
        "designation": user.designation,
        "department": user.department.name if user.department else "",
        "expires_at": exp,
        "message": "Activation link verified. Set your password to activate your account.",
    }


def activate_account_with_token(
    db: Session,
    *,
    raw_token: str,
    password: str,
    confirm_password: str,
) -> dict[str, Any]:
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")

    token_hash = hash_activation_token(raw_token)
    rec = db.scalar(select(ActivationToken).where(ActivationToken.token_hash == token_hash))
    if not rec:
        raise HTTPException(status_code=400, detail="Activation link is invalid.")
    if rec.used_at is not None:
        raise HTTPException(status_code=400, detail="This activation link has already been used.")
    if rec.revoked_at is not None:
        raise HTTPException(status_code=400, detail="This activation link has been revoked.")
    exp = _as_utc(rec.expires_at)
    if not exp or exp <= _utcnow():
        raise HTTPException(status_code=400, detail="This activation link has expired.")

    user = rec.user
    if not user or user.account_status in ("deactivated", "archived"):
        raise HTTPException(status_code=403, detail="This account is deactivated or archived.")

    now = _utcnow()
    user.hashed_password = hash_password(password)
    user.is_active = True
    user.account_status = "active"
    user.activated_at = now
    rec.used_at = now

    # Revoke any other pending tokens for safety
    others = db.scalars(
        select(ActivationToken).where(
            ActivationToken.user_id == user.id,
            ActivationToken.id != rec.id,
            ActivationToken.used_at.is_(None),
            ActivationToken.revoked_at.is_(None),
        )
    ).all()
    for ot in others:
        ot.revoked_at = now

    # Update scenario summary cleanly on first activation
    if user.onboarding_profile and "awaiting account activation" in (user.onboarding_profile.scenario_summary or "").lower():
        user.onboarding_profile.scenario_summary = "Account activated; ready to begin 90-day onboarding journey."

    record_security_event(
        db,
        event_type="account_activated",
        actor_user_id=user.id,
        actor_role=user.role.value,
        target_user_id=user.id,
    )
    db.commit()
    logger.info("lifecycle.account_activated user_id=%d", user.id)
    return {
        "status": "ok",
        "message": "Your AV Elevate account is now active. You can sign in with your work email and password.",
        "email": user.email,
    }


def request_password_reset(db: Session, email_raw: str) -> dict[str, Any]:
    """Generic non-enumerating password reset request; sends email only if SMTP is configured."""
    settings = get_settings()
    email_norm = email_raw.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email_norm))
    generic_msg = (
        "If an active account matches that email address, password reset instructions have been processed."
    )

    if not user or not user.is_active or user.account_status in ("deactivated", "archived"):
        return {"status": "ok", "message": generic_msg, "email_delivery_configured": is_email_configured()}

    now = _utcnow()
    # Revoke prior unused reset tokens
    prior = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.revoked_at.is_(None),
        )
    ).all()
    for pt in prior:
        pt.revoked_at = now

    raw_token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(minutes=max(10, settings.password_reset_expire_minutes))
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_activation_token(raw_token),
            expires_at=expires_at,
        )
    )
    record_security_event(
        db,
        event_type="password_reset_requested",
        target_user_id=user.id,
    )
    db.commit()

    reset_url = f"{settings.frontend_base_url.rstrip('/')}/reset-password?token={raw_token}"
    if is_email_configured():
        send_password_reset_email(
            recipient_email=user.email,
            recipient_name=user.full_name,
            reset_url=reset_url,
            expires_minutes=settings.password_reset_expire_minutes,
        )
    # Never expose raw reset tokens in public unauthenticated responses (even in dev!)
    return {"status": "ok", "message": generic_msg, "email_delivery_configured": is_email_configured()}


def verify_password_reset_token(db: Session, raw_token: str) -> dict[str, Any]:
    if not raw_token or len(raw_token) < 16:
        return {"valid": False, "message": "Invalid password reset link."}
    rec = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_activation_token(raw_token)))
    if not rec:
        return {"valid": False, "message": "Password reset link is invalid."}
    if rec.used_at is not None:
        return {"valid": False, "message": "This password reset link has already been used."}
    if rec.revoked_at is not None:
        return {"valid": False, "message": "This password reset link is no longer valid."}
    exp = _as_utc(rec.expires_at)
    if not exp or exp <= _utcnow():
        return {"valid": False, "message": "This password reset link has expired."}
    if not rec.user or not rec.user.is_active:
        return {"valid": False, "message": "This account is not active."}
    return {"valid": True, "email": rec.user.email, "expires_at": exp, "message": "Reset link verified."}


def confirm_password_reset(
    db: Session,
    *,
    raw_token: str,
    password: str,
    confirm_password: str,
) -> dict[str, Any]:
    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")

    rec = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_activation_token(raw_token)))
    if not rec or rec.used_at is not None or rec.revoked_at is not None:
        raise HTTPException(status_code=400, detail="Invalid, used, or revoked password reset token.")
    exp = _as_utc(rec.expires_at)
    if not exp or exp <= _utcnow():
        raise HTTPException(status_code=400, detail="Password reset token has expired.")
    user = rec.user
    if not user or not user.is_active:
        raise HTTPException(status_code=403, detail="Account is not active.")

    now = _utcnow()
    user.hashed_password = hash_password(password)
    user.token_version += 1  # Immediately revoke all existing JWT sessions
    rec.used_at = now
    record_security_event(
        db,
        event_type="password_reset_completed",
        actor_user_id=user.id,
        actor_role=user.role.value,
        target_user_id=user.id,
        details={"sessions_revoked": True},
    )
    db.commit()
    return {"status": "ok", "message": "Password updated successfully. All prior sessions have been signed out."}


def list_security_audit_logs(db: Session, limit: int = 100) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(SecurityAuditLog).order_by(SecurityAuditLog.created_at.desc()).limit(min(limit, 500))
    ).all()
    user_map = {u.id: u.full_name for u in db.scalars(select(User)).all()}
    return [
        {
            "id": r.id,
            "event_type": r.event_type,
            "actor_name": user_map.get(r.actor_user_id) if r.actor_user_id else None,
            "actor_role": r.actor_role,
            "target_name": user_map.get(r.target_user_id) if r.target_user_id else None,
            "details_json": r.details_json,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


def evaluate_deletion_eligibility(db: Session, employee_id: int) -> dict[str, Any]:
    """Check whether an employee account has zero retention-bound history and may be permanently deleted."""
    from sqlalchemy import func as sa_func
    from app.models import (
        CopilotConversation,
        FeedbackSurvey,
        Goal,
        Intervention,
        NudgeAuditLog,
        PerformanceReview,
        ShadowingSession,
        SmartNudge,
    )
    from app.models.enums import NudgeStatus

    emp = db.get(User, employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee account not found.")
    if emp.role != UserRole.EMPLOYEE:
        return {
            "employee_id": emp.id,
            "full_name": emp.full_name,
            "email": emp.email,
            "eligible": False,
            "reasons": ["Only employee accounts may be evaluated for permanent deletion (managers/HR are protected)."],
            "counts": {},
            "recommended_action": "archive",
        }

    profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.employee_id == emp.id))
    reasons: list[str] = []
    counts: dict[str, int] = {}

    if emp.activated_at is not None or emp.hashed_password is not None:
        reasons.append("Account has already been activated by the employee.")

    if profile:
        completed_tasks = db.scalar(
            select(sa_func.count(OnboardingTask.id)).where(
                OnboardingTask.profile_id == profile.id,
                OnboardingTask.status == TaskStatus.COMPLETED,
            )
        ) or 0
        counts["completed_tasks"] = completed_tasks
        if completed_tasks > 0:
            reasons.append(f"{completed_tasks} completed onboarding task(s) must be retained.")

        completed_ms = db.scalar(
            select(sa_func.count(Milestone.id)).where(
                Milestone.profile_id == profile.id,
                Milestone.status == TaskStatus.COMPLETED,
            )
        ) or 0
        counts["completed_milestones"] = completed_ms
        if completed_ms > 0:
            reasons.append(f"{completed_ms} completed milestone(s) must be retained.")

        submitted_docs = db.scalar(
            select(sa_func.count(OnboardingDocument.id)).where(
                OnboardingDocument.profile_id == profile.id,
                (OnboardingDocument.status != DocumentStatus.PENDING)
                | OnboardingDocument.stored_filename.is_not(None),
            )
        ) or 0
        counts["submitted_documents"] = submitted_docs
        if submitted_docs > 0:
            reasons.append(f"{submitted_docs} submitted/verified document(s) exist.")

        goals_cnt = db.scalar(select(sa_func.count(Goal.id)).where(Goal.profile_id == profile.id)) or 0
        counts["goals"] = goals_cnt
        if goals_cnt > 0:
            reasons.append(f"{goals_cnt} development goal record(s) exist.")

        shadow_cnt = db.scalar(select(sa_func.count(ShadowingSession.id)).where(ShadowingSession.profile_id == profile.id)) or 0
        counts["shadowing_sessions"] = shadow_cnt
        if shadow_cnt > 0:
            reasons.append(f"{shadow_cnt} role shadowing record(s) exist.")

        reviews_cnt = db.scalar(select(sa_func.count(PerformanceReview.id)).where(PerformanceReview.profile_id == profile.id)) or 0
        counts["reviews"] = reviews_cnt
        if reviews_cnt > 0:
            reasons.append(f"{reviews_cnt} performance review/observation record(s) exist.")

        interventions_cnt = db.scalar(select(sa_func.count(Intervention.id)).where(Intervention.profile_id == profile.id)) or 0
        counts["interventions"] = interventions_cnt
        if interventions_cnt > 0:
            reasons.append(f"{interventions_cnt} intervention record(s) must be retained for auditability.")

        # Any nudge acted upon by a human actor (acknowledged, escalated, resolved, dismissed)
        human_nudge_audits = db.scalar(
            select(sa_func.count(NudgeAuditLog.id))
            .join(SmartNudge, NudgeAuditLog.nudge_id == SmartNudge.id)
            .where(
                SmartNudge.profile_id == profile.id,
                NudgeAuditLog.actor_user_id.is_not(None),
                NudgeAuditLog.to_status.in_(["acknowledged", "in_progress", "escalated", "resolved", "dismissed"]),
            )
        ) or 0
        counts["human_acted_nudges"] = human_nudge_audits
        if human_nudge_audits > 0:
            reasons.append(f"{human_nudge_audits} human-acted nudge audit record(s) must be retained.")

    fb_cnt = db.scalar(select(sa_func.count(FeedbackSurvey.id)).where(FeedbackSurvey.employee_id == emp.id)) or 0
    counts["feedback_surveys"] = fb_cnt
    if fb_cnt > 0:
        reasons.append(f"{fb_cnt} feedback/survey submission(s) must be retained.")

    lp_started = db.scalar(
        select(sa_func.count(LearningProgress.id)).where(
            LearningProgress.user_id == emp.id,
            LearningProgress.status != "not_started",
        )
    ) or 0
    counts["learning_activity"] = lp_started
    if lp_started > 0:
        reasons.append(f"{lp_started} active/completed learning module(s) exist.")

    conv_cnt = db.scalar(select(sa_func.count(CopilotConversation.id)).where(CopilotConversation.user_id == emp.id)) or 0
    counts["copilot_conversations"] = conv_cnt
    if conv_cnt > 0:
        reasons.append(f"{conv_cnt} Copilot conversation record(s) exist.")

    eligible = len(reasons) == 0
    return {
        "employee_id": emp.id,
        "full_name": emp.full_name,
        "email": emp.email,
        "eligible": eligible,
        "reasons": reasons,
        "counts": counts,
        "recommended_action": "permanent_delete" if eligible else "archive",
    }


def archive_employee(
    db: Session,
    *,
    employee_id: int,
    actor_hr: User,
    reason: str | None = None,
) -> dict[str, Any]:
    """Safe soft-delete/archive preserving all historical records & audit trails."""
    from app.models import SmartNudge
    from app.models.enums import NudgeStatus

    emp = db.get(User, employee_id)
    if not emp or emp.role != UserRole.EMPLOYEE:
        raise HTTPException(status_code=404, detail="Employee account not found.")
    if emp.account_status == "archived":
        return get_employee_lifecycle_detail(db, employee_id)

    now = _utcnow()
    emp.is_active = False
    emp.account_status = "archived"
    emp.archived_at = now
    emp.archived_by_id = actor_hr.id
    emp.archive_reason = (reason or "Archived by HR.").strip()[:500]
    emp.token_version += 1  # Immediately revoke all active JWT sessions

    # Revoke unused activation & reset tokens
    for tok in db.scalars(
        select(ActivationToken).where(
            ActivationToken.user_id == emp.id,
            ActivationToken.used_at.is_(None),
            ActivationToken.revoked_at.is_(None),
        )
    ).all():
        tok.revoked_at = now
    for rtok in db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == emp.id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.revoked_at.is_(None),
        )
    ).all():
        rtok.revoked_at = now

    # Dismiss open nudges so archived joiner disappears from active friction queues
    if emp.onboarding_profile:
        for n in db.scalars(
            select(SmartNudge).where(
                SmartNudge.profile_id == emp.onboarding_profile.id,
                SmartNudge.status.in_([
                    NudgeStatus.DETECTED,
                    NudgeStatus.ACTIVE,
                    NudgeStatus.OPEN,
                    NudgeStatus.ACKNOWLEDGED,
                    NudgeStatus.IN_PROGRESS,
                    NudgeStatus.ESCALATED,
                ]),
            )
        ).all():
            n.status = NudgeStatus.DISMISSED
            n.resolved_by_id = actor_hr.id
            n.resolved_at = now

    record_security_event(
        db,
        event_type="employee_archived",
        actor_user_id=actor_hr.id,
        actor_role=actor_hr.role.value,
        target_user_id=emp.id,
        details={"reason": emp.archive_reason, "sessions_revoked": True},
    )
    db.commit()
    return get_employee_lifecycle_detail(db, employee_id)


def restore_employee(
    db: Session,
    *,
    employee_id: int,
    actor_hr: User,
) -> dict[str, Any]:
    """Restore an archived employee cleanly (preserving pending vs active password state)."""
    emp = db.get(User, employee_id)
    if not emp or emp.role != UserRole.EMPLOYEE:
        raise HTTPException(status_code=404, detail="Employee account not found.")
    if emp.account_status != "archived":
        raise HTTPException(status_code=400, detail="Only archived employees can be restored.")

    if emp.hashed_password:
        emp.account_status = "active"
        emp.is_active = True
    else:
        emp.account_status = "pending_activation"
        emp.is_active = False

    emp.archived_at = None
    emp.archived_by_id = None
    emp.archive_reason = None

    record_security_event(
        db,
        event_type="employee_restored",
        actor_user_id=actor_hr.id,
        actor_role=actor_hr.role.value,
        target_user_id=emp.id,
        details={"restored_status": emp.account_status},
    )
    db.commit()
    if emp.onboarding_profile:
        evaluate_profile_nudges(db, emp.onboarding_profile.id, actor_user_id=actor_hr.id, trigger="employee_restored")
    return get_employee_lifecycle_detail(db, employee_id)


def permanently_delete_employee(
    db: Session,
    *,
    employee_id: int,
    actor_hr: User,
    confirm_email: str,
) -> dict[str, Any]:
    """Permanently delete ONLY an unactivated employee with zero retention-bound business records."""
    from sqlalchemy import delete as sa_delete
    from app.models import NudgeAuditLog, SmartNudge

    emp = db.get(User, employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee account not found.")
    if emp.email.lower() != confirm_email.strip().lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation email does not match the employee's email address.",
        )

    elig = evaluate_deletion_eligibility(db, employee_id)
    if not elig["eligible"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "Permanent deletion is blocked because business or audit records must be retained. Use Archive instead.",
                "reasons": elig["reasons"],
            },
        )

    emp_email = emp.email
    emp_name = emp.full_name
    emp_id = emp.id
    profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.employee_id == emp_id))

    try:
        # Remove only unstarted auto-generated onboarding templates cleanly under FK constraints
        if profile:
            nudge_ids = list(
                db.scalars(select(SmartNudge.id).where(SmartNudge.profile_id == profile.id)).all()
            )
            if nudge_ids:
                db.execute(sa_delete(NudgeAuditLog).where(NudgeAuditLog.nudge_id.in_(nudge_ids)))
                db.execute(sa_delete(SmartNudge).where(SmartNudge.id.in_(nudge_ids)))
            db.execute(sa_delete(OnboardingTask).where(OnboardingTask.profile_id == profile.id))
            db.execute(sa_delete(Milestone).where(Milestone.profile_id == profile.id))
            db.execute(sa_delete(OnboardingDocument).where(OnboardingDocument.profile_id == profile.id))
            db.execute(sa_delete(IntroductionRequest).where(IntroductionRequest.profile_id == profile.id))
            db.execute(sa_delete(OnboardingProfile).where(OnboardingProfile.id == profile.id))

        db.execute(sa_delete(LearningProgress).where(LearningProgress.user_id == emp_id))
        db.execute(sa_delete(ActivationToken).where(ActivationToken.user_id == emp_id))
        db.execute(sa_delete(PasswordResetToken).where(PasswordResetToken.user_id == emp_id))
        db.delete(emp)
        db.flush()

        # Record administrative deletion event with safe metadata (target_user_id=NULL after delete)
        record_security_event(
            db,
            event_type="employee_permanently_deleted",
            actor_user_id=actor_hr.id,
            actor_role=actor_hr.role.value,
            target_user_id=None,
            details={
                "deleted_employee_id": emp_id,
                "deleted_email_domain": emp_email.split("@")[-1],
                "deleted_name": emp_name,
            },
        )
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        logger.error("lifecycle.delete_failed error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="Could not permanently delete employee due to database integrity constraints. Use Archive instead.",
        ) from exc

    return {
        "status": "deleted",
        "deleted_employee_id": emp_id,
        "deleted_email": emp_email,
        "message": f"{emp_name} ({emp_email}) was permanently deleted.",
    }
