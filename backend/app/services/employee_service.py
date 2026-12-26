"""Business logic for the Phase 2 New Joiner / Employee experience.

Separates database queries, ownership validation, progress recalculation,
and secure file handling from FastAPI route definitions.
"""

import json
import re
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    DocumentStatus,
    FeedbackSurvey,
    Goal,
    IntroductionRequest,
    LearningProgress,
    Milestone,
    OnboardingAnnouncement,
    OnboardingDocument,
    OnboardingPhase,
    OnboardingProfile,
    OnboardingTask,
    PolicyResource,
    ShadowingSession,
    TaskStatus,
    User,
    UserRole,
)

PHASE_META = {
    OnboardingPhase.PRE_JOINING: (
        "Pre-Joining",
        "Before Day 1",
        "Documentation, welcome communication, manager briefing, buddy introduction, and readiness.",
    ),
    OnboardingPhase.DAY_1_30: (
        "Day 1–30",
        "Foundation",
        "Joining essentials, orientation, systems setup, POSH & policy training, role learning, and shadowing.",
    ),
    OnboardingPhase.DAY_30_90: (
        "Day 30–90",
        "Enablement",
        "30-day survey, skip-level alignment, role discussion, 90-day milestone review, and exit survey.",
    ),
}

STATUS_LABELS = {
    TaskStatus.PENDING: "NOT STARTED",
    TaskStatus.IN_PROGRESS: "IN PROGRESS",
    TaskStatus.COMPLETED: "COMPLETED",
    TaskStatus.BLOCKED: "BLOCKED",
    TaskStatus.OVERDUE: "OVERDUE",
}

STATUS_INPUT_MAP = {
    "pending": TaskStatus.PENDING,
    "in_progress": TaskStatus.IN_PROGRESS,
    "completed": TaskStatus.COMPLETED,
    "NOT STARTED": TaskStatus.PENDING,
    "IN PROGRESS": TaskStatus.IN_PROGRESS,
    "COMPLETED": TaskStatus.COMPLETED,
}

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".txt"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_employee_profile(db: Session, employee_id: int) -> OnboardingProfile:
    profile = db.scalar(
        select(OnboardingProfile).where(OnboardingProfile.employee_id == employee_id)
    )
    if not profile or profile.employee.role != UserRole.EMPLOYEE:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee onboarding profile not found for employee_id={employee_id}.",
        )
    return profile


def list_employee_directory(db: Session) -> list[dict]:
    profiles = db.scalars(select(OnboardingProfile).order_by(OnboardingProfile.id)).all()
    items = []
    for p in profiles:
        emp = p.employee
        items.append(
            {
                "id": emp.id,
                "full_name": emp.full_name,
                "email": emp.email,
                "designation": emp.designation,
                "department": emp.department.name,
                "progress_percent": p.progress_percent,
                "current_phase": p.current_phase.value,
                "health_status": p.health_status.value,
            }
        )
    return items


def serialize_contact(user: User | None, relation_type: str | None = None) -> dict | None:
    if not user:
        return None
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "designation": user.designation,
        "department": user.department.name if user.department else None,
        "relation_type": relation_type,
    }


def serialize_profile(profile: OnboardingProfile) -> dict:
    emp = profile.employee
    today = date.today()
    days_elapsed = max(0, (today - profile.start_date).days)
    days_remaining = max(0, (profile.target_90_day_date - today).days)
    phase_label = PHASE_META[profile.current_phase][0]
    return {
        "id": emp.id,
        "profile_id": profile.id,
        "full_name": emp.full_name,
        "email": emp.email,
        "designation": emp.designation,
        "department": emp.department.name,
        "department_description": emp.department.description,
        "current_phase": profile.current_phase.value,
        "current_phase_label": phase_label,
        "progress_percent": profile.progress_percent,
        "start_date": profile.start_date,
        "target_90_day_date": profile.target_90_day_date,
        "days_elapsed": days_elapsed,
        "days_remaining": days_remaining,
        "health_status": profile.health_status.value,
        "scenario_summary": profile.scenario_summary,
        "manager_feedback_pending": profile.manager_feedback_pending,
        "manager": serialize_contact(profile.manager, "manager"),
        "buddy": serialize_contact(profile.buddy, "buddy"),
    }


def serialize_task(task: OnboardingTask, task_map: dict[int, OnboardingTask], user_map: dict[int, str]) -> dict:
    dep = task_map.get(task.depends_on_task_id) if task.depends_on_task_id else None
    dep_met = True if dep is None else dep.status == TaskStatus.COMPLETED
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "phase": task.phase.value,
        "phase_label": PHASE_META[task.phase][0],
        "category": task.category,
        "status": task.status.value,
        "status_label": STATUS_LABELS.get(task.status, task.status.value.upper()),
        "owner_type": task.owner_type.value,
        "responsible_name": user_map.get(task.responsible_user_id) if task.responsible_user_id else None,
        "is_mandatory": task.is_mandatory,
        "employee_editable": task.employee_editable,
        "why_it_matters": task.why_it_matters,
        "depends_on_task_id": task.depends_on_task_id,
        "depends_on_task_title": dep.title if dep else None,
        "dependency_met": dep_met,
        "due_date": task.due_date,
        "completed_at": task.completed_at,
    }


def _load_user_names(db: Session) -> dict[int, str]:
    users = db.scalars(select(User)).all()
    return {u.id: u.full_name for u in users}


def recalculate_profile_progress(db: Session, profile: OnboardingProfile) -> tuple[int, int, int]:
    tasks = db.scalars(
        select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)
    ).all()
    total = len(tasks)
    if total == 0:
        profile.progress_percent = 0
        return 0, 0, 0
    completed = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)
    pct = round((completed / total) * 100)
    profile.progress_percent = pct

    # Derive current phase gracefully from task completion
    pre_done = all(t.status == TaskStatus.COMPLETED for t in tasks if t.phase == OnboardingPhase.PRE_JOINING)
    d30_tasks = [t for t in tasks if t.phase == OnboardingPhase.DAY_1_30]
    d30_done = all(t.status == TaskStatus.COMPLETED for t in d30_tasks) if d30_tasks else False
    if not pre_done:
        profile.current_phase = OnboardingPhase.PRE_JOINING
    elif d30_done or pct >= 60:
        profile.current_phase = OnboardingPhase.DAY_30_90
    else:
        profile.current_phase = OnboardingPhase.DAY_1_30

    return pct, completed, total


def get_tasks_for_profile(db: Session, profile: OnboardingProfile, phase_filter: str | None = None, status_filter: str | None = None) -> list[dict]:
    query = (
        select(OnboardingTask)
        .where(OnboardingTask.profile_id == profile.id)
        .order_by(OnboardingTask.sort_order, OnboardingTask.id)
    )
    all_tasks = db.scalars(query).all()
    task_map = {t.id: t for t in all_tasks}
    user_map = _load_user_names(db)

    filtered = all_tasks
    if phase_filter:
        filtered = [t for t in filtered if t.phase.value == phase_filter]
    if status_filter:
        target = STATUS_INPUT_MAP.get(status_filter)
        if target:
            filtered = [t for t in filtered if t.status == target]

    return [serialize_task(t, task_map, user_map) for t in filtered]


def get_milestones_for_profile(db: Session, profile: OnboardingProfile) -> list[dict]:
    milestones = db.scalars(
        select(Milestone)
        .where(Milestone.profile_id == profile.id)
        .order_by(Milestone.target_day, Milestone.id)
    ).all()
    return [
        {
            "id": m.id,
            "title": m.title,
            "phase": m.phase.value,
            "phase_label": PHASE_META[m.phase][0],
            "target_day": m.target_day,
            "due_date": m.due_date,
            "status": m.status.value,
            "status_label": STATUS_LABELS.get(m.status, m.status.value.upper()),
            "completed_at": m.completed_at,
        }
        for m in milestones
    ]


def get_phases_payload(db: Session, profile: OnboardingProfile) -> list[dict]:
    all_tasks = db.scalars(
        select(OnboardingTask)
        .where(OnboardingTask.profile_id == profile.id)
        .order_by(OnboardingTask.sort_order, OnboardingTask.id)
    ).all()
    task_map = {t.id: t for t in all_tasks}
    user_map = _load_user_names(db)
    milestones = get_milestones_for_profile(db, profile)

    result = []
    for phase_enum in (OnboardingPhase.PRE_JOINING, OnboardingPhase.DAY_1_30, OnboardingPhase.DAY_30_90):
        label, window, desc = PHASE_META[phase_enum]
        ptasks = [t for t in all_tasks if t.phase == phase_enum]
        done = sum(1 for t in ptasks if t.status == TaskStatus.COMPLETED)
        in_prog = sum(1 for t in ptasks if t.status == TaskStatus.IN_PROGRESS)
        pending = len(ptasks) - done - in_prog
        pct = round((done / len(ptasks)) * 100) if ptasks else 0

        result.append(
            {
                "phase": phase_enum.value,
                "label": label,
                "window": window,
                "description": desc,
                "total_tasks": len(ptasks),
                "completed_tasks": done,
                "in_progress_tasks": in_prog,
                "pending_tasks": pending,
                "progress_percent": pct,
                "tasks": [serialize_task(t, task_map, user_map) for t in ptasks],
                "milestones": [m for m in milestones if m["phase"] == phase_enum.value],
            }
        )
    return result


def update_task_status(db: Session, profile: OnboardingProfile, task_id: int, new_status_raw: str) -> dict:
    task = db.scalar(
        select(OnboardingTask).where(
            OnboardingTask.id == task_id,
            OnboardingTask.profile_id == profile.id,
        )
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found for this employee.",
        )

    if not task.employee_editable:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This activity is owned by {task.owner_type.value.upper()} and cannot be changed directly by the employee.",
        )

    new_status = STATUS_INPUT_MAP.get(new_status_raw)
    if not new_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid status. Use pending, in_progress, or completed.",
        )

    task.status = new_status
    task.completed_at = _utcnow() if new_status == TaskStatus.COMPLETED else None
    db.flush()

    pct, completed, total = recalculate_profile_progress(db, profile)
    db.commit()
    # Lightweight single-profile friction re-evaluation (no full DB scan)
    from app.services.nudge_engine import evaluate_profile_nudges
    evaluate_profile_nudges(db, profile.id, actor_user_id=profile.employee_id, trigger="employee_task_update")
    db.refresh(task)

    all_tasks = db.scalars(
        select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)
    ).all()
    task_map = {t.id: t for t in all_tasks}
    user_map = _load_user_names(db)

    return {
        "task": serialize_task(task, task_map, user_map),
        "overall_progress_percent": pct,
        "completed_tasks": completed,
        "total_tasks": total,
    }


def _build_recommendations(profile: OnboardingProfile, tasks: list[dict], pending_docs: int) -> list[dict]:
    recs: list[dict] = []
    if profile.manager_feedback_pending:
        recs.append(
            {
                "title": "Prepare for manager feedback check-in",
                "reason": "Your technical training is complete and manager feedback from your lead is pending.",
                "priority": "high",
                "action_label": "Open Development",
                "action_path": "/employee/development",
            }
        )
    posh_pending = next((t for t in tasks if "POSH" in t["title"] and t["status"] != "completed"), None)
    if posh_pending:
        recs.append(
            {
                "title": "Complete mandatory POSH awareness training",
                "reason": "Required within Day 1–30 to satisfy workplace compliance.",
                "priority": "high",
                "action_label": "Go to Learning",
                "action_path": "/employee/resources",
            }
        )
    if pending_docs > 0:
        recs.append(
            {
                "title": f"Upload {pending_docs} pending joining document{'s' if pending_docs > 1 else ''}",
                "reason": "Keeping payroll and verification paperwork current avoids delays.",
                "priority": "medium",
                "action_label": "Open Document Centre",
                "action_path": "/employee/documents",
            }
        )
    next_in_progress = next((t for t in tasks if t["status"] == "in_progress" and t["employee_editable"]), None)
    if next_in_progress:
        recs.append(
            {
                "title": f"Continue: {next_in_progress['title']}",
                "reason": "Already in progress — finishing this advances your current onboarding phase.",
                "priority": "medium",
                "action_label": "View Journey",
                "action_path": "/employee/timeline",
            }
        )
    if not recs:
        recs.append(
            {
                "title": "Submit your onboarding experience feedback",
                "reason": "Your reflections help improve onboarding for future cohorts.",
                "priority": "low",
                "action_label": "Give Feedback",
                "action_path": "/employee/feedback",
            }
        )
    return recs[:4]


def get_overview_payload(db: Session, profile: OnboardingProfile) -> dict:
    tasks = get_tasks_for_profile(db, profile)
    milestones = get_milestones_for_profile(db, profile)
    phases = get_phases_payload(db, profile)

    completed = [t for t in tasks if t["status"] == "completed"]
    in_progress = [t for t in tasks if t["status"] == "in_progress"]
    pending = [t for t in tasks if t["status"] == "pending"]
    upcoming = sorted(
        [t for t in tasks if t["status"] != "completed" and t["due_date"] is not None],
        key=lambda t: t["due_date"],
    )[:5]

    next_milestone = next((m for m in milestones if m["status"] != "completed"), None)

    docs = db.scalars(
        select(OnboardingDocument).where(OnboardingDocument.profile_id == profile.id)
    ).all()
    pending_docs = sum(1 for d in docs if d.status == DocumentStatus.PENDING)

    dept_name = profile.employee.department.name
    announcements = db.scalars(
        select(OnboardingAnnouncement)
        .where(
            or_(
                OnboardingAnnouncement.department_scope.is_(None),
                OnboardingAnnouncement.department_scope == dept_name,
            )
        )
        .order_by(OnboardingAnnouncement.published_at.desc())
        .limit(4)
    ).all()

    return {
        "profile": serialize_profile(profile),
        "stats": {
            "total_tasks": len(tasks),
            "completed_tasks": len(completed),
            "in_progress_tasks": len(in_progress),
            "pending_tasks": len(pending),
            "pending_documents": pending_docs,
            "total_documents": len(docs),
        },
        "next_milestone": next_milestone,
        "upcoming_activities": upcoming,
        "pending_activities": [t for t in tasks if t["status"] != "completed"][:6],
        "completed_activities": completed[-5:][::-1],
        "phase_summaries": [
            {
                "phase": p["phase"],
                "label": p["label"],
                "window": p["window"],
                "progress_percent": p["progress_percent"],
                "completed_tasks": p["completed_tasks"],
                "total_tasks": p["total_tasks"],
            }
            for p in phases
        ],
        "announcements": [
            {
                "id": a.id,
                "title": a.title,
                "body": a.body,
                "category": a.category,
                "department_scope": a.department_scope,
                "published_at": a.published_at,
            }
            for a in announcements
        ],
        "recommendations": _build_recommendations(profile, tasks, pending_docs),
    }


def list_documents(db: Session, profile: OnboardingProfile) -> list[dict]:
    docs = db.scalars(
        select(OnboardingDocument)
        .where(OnboardingDocument.profile_id == profile.id)
        .order_by(OnboardingDocument.id)
    ).all()
    return [
        {
            "id": d.id,
            "title": d.title,
            "doc_type": d.doc_type,
            "description": d.description,
            "is_required": d.is_required,
            "status": d.status.value,
            "original_filename": d.original_filename,
            "content_type": d.content_type,
            "file_size_bytes": d.file_size_bytes,
            "submitted_at": d.submitted_at,
            "updated_at": d.updated_at,
            "download_url": (
                f"/api/v1/employee/{profile.employee_id}/documents/{d.id}/download"
                if d.stored_filename
                else None
            ),
        }
        for d in docs
    ]


def _sanitize_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)[:120]


async def save_document_upload(
    db: Session,
    profile: OnboardingProfile,
    document_id: int,
    upload: UploadFile,
) -> dict:
    settings = get_settings()
    doc = db.scalar(
        select(OnboardingDocument).where(
            OnboardingDocument.id == document_id,
            OnboardingDocument.profile_id == profile.id,
        )
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document record not found for this employee.",
        )

    if not upload.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    safe_original = _sanitize_filename(upload.filename)
    ext = Path(safe_original).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}.",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    content = await upload.read(max_bytes + 1)
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb} MB.",
        )

    emp_dir = (Path(settings.upload_dir).resolve() / "documents" / str(profile.employee_id)).resolve()
    emp_dir.mkdir(parents=True, exist_ok=True)

    # Validate magic-byte file signatures for binary document formats
    _MAGIC_PREFIXES: dict[str, tuple[bytes, ...]] = {
        ".pdf": (b"%PDF",),
        ".png": (b"\x89PNG\r\n\x1a\n",),
        ".jpg": (b"\xff\xd8\xff",),
        ".jpeg": (b"\xff\xd8\xff",),
        ".docx": (b"PK\x03\x04",),
    }
    expected_sigs = _MAGIC_PREFIXES.get(ext)
    if expected_sigs and not any(content.startswith(sig) for sig in expected_sigs):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File content does not match the '{ext}' document format.",
        )

    stored_name = f"{uuid.uuid4().hex}{ext}"
    target_path = (emp_dir / stored_name).resolve()

    # Prevent path traversal outside employee directory
    if not target_path.is_relative_to(emp_dir):
        raise HTTPException(status_code=400, detail="Invalid file path.")

    target_path.write_bytes(content)

    doc.original_filename = safe_original
    doc.stored_filename = stored_name
    doc.content_type = upload.content_type or "application/octet-stream"
    doc.file_size_bytes = len(content)
    doc.file_url = str(Path("documents") / str(profile.employee_id) / stored_name)
    doc.status = DocumentStatus.SUBMITTED
    doc.submitted_at = _utcnow()
    db.commit()
    db.refresh(doc)

    return {
        "id": doc.id,
        "title": doc.title,
        "doc_type": doc.doc_type,
        "description": doc.description,
        "is_required": doc.is_required,
        "status": doc.status.value,
        "original_filename": doc.original_filename,
        "content_type": doc.content_type,
        "file_size_bytes": doc.file_size_bytes,
        "submitted_at": doc.submitted_at,
        "updated_at": doc.updated_at,
        "download_url": f"/api/v1/employee/{profile.employee_id}/documents/{doc.id}/download",
    }


def resolve_document_path(db: Session, employee_id: int, document_id: int) -> tuple[Path, OnboardingDocument]:
    doc = db.scalar(select(OnboardingDocument).where(OnboardingDocument.id == document_id))
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    profile = db.scalar(
        select(OnboardingProfile).where(OnboardingProfile.id == doc.profile_id)
    )
    if not profile or profile.employee_id != employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employees may only access their own onboarding documents.",
        )

    if not doc.stored_filename:
        raise HTTPException(status_code=404, detail="No file has been uploaded for this document yet.")

    settings = get_settings()
    emp_dir = (Path(settings.upload_dir).resolve() / "documents" / str(employee_id)).resolve()
    file_path = (emp_dir / doc.stored_filename).resolve()
    if not file_path.is_relative_to(emp_dir) or not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk.")

    return file_path, doc


def list_learning_resources(
    db: Session,
    profile: OnboardingProfile,
    search: str | None = None,
    category: str | None = None,
    status_filter: str | None = None,
) -> list[dict]:
    resources = db.scalars(
        select(PolicyResource).where(PolicyResource.is_approved.is_(True)).order_by(PolicyResource.id)
    ).all()
    progress_map = {
        lp.resource_id: lp
        for lp in db.scalars(
            select(LearningProgress).where(LearningProgress.user_id == profile.employee_id)
        ).all()
    }

    dept_name = profile.employee.department.name
    items = []
    for res in resources:
        # Include org-wide resources plus matching department resources
        if res.department_scope and res.department_scope != dept_name:
            continue
        if category and category != "all" and res.category != category:
            continue
        if search:
            needle = search.lower().strip()
            hay = f"{res.title} {res.summary or ''} {res.category} {res.content}".lower()
            if needle not in hay:
                continue

        lp = progress_map.get(res.id)
        prog_status = lp.status if lp else "not_started"
        if status_filter and status_filter != "all" and prog_status != status_filter:
            continue

        options = json.loads(res.knowledge_check_options) if res.knowledge_check_options else []
        items.append(
            {
                "id": res.id,
                "title": res.title,
                "category": res.category,
                "resource_type": res.resource_type,
                "department_scope": res.department_scope,
                "role_scope": res.role_scope,
                "duration_minutes": res.duration_minutes,
                "is_mandatory": res.is_mandatory,
                "summary": res.summary,
                "content": res.content,
                "knowledge_check_question": res.knowledge_check_question,
                "knowledge_check_options": options,
                "progress_status": prog_status,
                "opened_at": lp.opened_at if lp else None,
                "knowledge_check_passed": lp.knowledge_check_passed if lp else False,
                "completed_at": lp.completed_at if lp else None,
            }
        )
    return items


def mark_resource_opened(db: Session, profile: OnboardingProfile, resource_id: int) -> dict:
    """Marks resource as in_progress when opened — NEVER auto-completes."""
    res = db.scalar(select(PolicyResource).where(PolicyResource.id == resource_id))
    if not res:
        raise HTTPException(status_code=404, detail="Learning resource not found.")

    lp = db.scalar(
        select(LearningProgress).where(
            LearningProgress.user_id == profile.employee_id,
            LearningProgress.resource_id == resource_id,
        )
    )
    if not lp:
        lp = LearningProgress(
            user_id=profile.employee_id,
            resource_id=resource_id,
            status="in_progress",
            opened_at=_utcnow(),
        )
        db.add(lp)
    else:
        if not lp.opened_at:
            lp.opened_at = _utcnow()
        if lp.status == "not_started":
            lp.status = "in_progress"
    db.commit()
    db.refresh(lp)
    return {
        "resource_id": resource_id,
        "progress_status": lp.status,
        "opened_at": lp.opened_at,
        "knowledge_check_passed": lp.knowledge_check_passed,
        "completed_at": lp.completed_at,
    }


def complete_learning_resource(
    db: Session,
    profile: OnboardingProfile,
    resource_id: int,
    selected_option_index: int | None = None,
) -> dict:
    res = db.scalar(select(PolicyResource).where(PolicyResource.id == resource_id))
    if not res:
        raise HTTPException(status_code=404, detail="Learning resource not found.")

    lp = db.scalar(
        select(LearningProgress).where(
            LearningProgress.user_id == profile.employee_id,
            LearningProgress.resource_id == resource_id,
        )
    )
    if not lp:
        lp = LearningProgress(
            user_id=profile.employee_id,
            resource_id=resource_id,
            opened_at=_utcnow(),
        )
        db.add(lp)

    if res.knowledge_check_question and res.knowledge_check_answer is not None:
        if selected_option_index is None:
            raise HTTPException(
                status_code=400,
                detail="Please answer the knowledge check question to complete this module.",
            )
        if selected_option_index != res.knowledge_check_answer:
            lp.status = "in_progress"
            db.commit()
            return {
                "resource_id": resource_id,
                "progress_status": lp.status,
                "knowledge_check_passed": False,
                "completed_at": lp.completed_at,
                "message": "Not quite right. Review the resource content and try the knowledge check again.",
            }
        lp.knowledge_check_passed = True

    lp.status = "completed"
    lp.completed_at = _utcnow()
    db.commit()
    db.refresh(lp)
    return {
        "resource_id": resource_id,
        "progress_status": lp.status,
        "knowledge_check_passed": lp.knowledge_check_passed,
        "completed_at": lp.completed_at,
        "message": "Module completed and recorded in your learning profile.",
    }


def get_people_payload(db: Session, profile: OnboardingProfile) -> dict:
    dept = profile.employee.department
    teammates = db.scalars(
        select(User)
        .where(User.department_id == dept.id, User.id != profile.employee_id)
        .order_by(User.full_name)
    ).all()
    team_cards = [
        serialize_contact(
            u,
            "manager"
            if profile.manager_id == u.id
            else ("buddy" if profile.buddy_id == u.id else "team"),
        )
        for u in teammates
    ]

    shadowing = db.scalars(
        select(ShadowingSession)
        .where(ShadowingSession.profile_id == profile.id)
        .order_by(ShadowingSession.scheduled_date, ShadowingSession.id)
    ).all()

    intros = db.scalars(
        select(IntroductionRequest)
        .where(IntroductionRequest.profile_id == profile.id)
        .order_by(IntroductionRequest.created_at.desc())
    ).all()

    buddy_intro = next((i for i in intros if i.relation_type == "buddy"), None)
    buddy_status = buddy_intro.status if buddy_intro else "pending"

    return {
        "department": dept.name,
        "manager": serialize_contact(profile.manager, "manager"),
        "buddy": serialize_contact(profile.buddy, "buddy"),
        "buddy_intro_status": buddy_status,
        "team_members": team_cards,
        "shadowing_contacts": [
            {
                "id": s.id,
                "mentor_name": s.mentor_name,
                "topic": s.topic,
                "scheduled_date": s.scheduled_date,
                "status": s.status.value,
                "notes": s.notes,
            }
            for s in shadowing
        ],
        "introduction_requests": [
            {
                "id": i.id,
                "contact_name": i.contact_name,
                "contact_role": i.contact_role,
                "contact_email": i.contact_email,
                "relation_type": i.relation_type,
                "preferred_date": i.preferred_date,
                "note": i.note,
                "status": i.status,
                "created_at": i.created_at,
            }
            for i in intros
        ],
    }


def create_introduction_request(db: Session, profile: OnboardingProfile, payload: dict) -> dict:
    req = IntroductionRequest(
        profile_id=profile.id,
        contact_name=payload["contact_name"],
        contact_role=payload["contact_role"],
        contact_email=payload.get("contact_email"),
        relation_type=payload["relation_type"],
        preferred_date=payload.get("preferred_date"),
        note=payload.get("note"),
        status="scheduled" if payload.get("preferred_date") else "requested",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "contact_name": req.contact_name,
        "contact_role": req.contact_role,
        "contact_email": req.contact_email,
        "relation_type": req.relation_type,
        "preferred_date": req.preferred_date,
        "note": req.note,
        "status": req.status,
        "created_at": req.created_at,
    }


def get_feedback_forms_and_history(db: Session, profile: OnboardingProfile) -> dict:
    records = db.scalars(
        select(FeedbackSurvey)
        .where(
            FeedbackSurvey.employee_id == profile.employee_id,
            FeedbackSurvey.feedback_type.in_(["general", "manager", "buddy", "learning"]),
        )
        .order_by(FeedbackSurvey.submitted_at.desc())
    ).all()

    forms = [
        {
            "feedback_type": "general",
            "title": "General Onboarding Feedback",
            "description": "Share what is working well and where you encountered friction.",
            "questions": [
                {"key": "ease_of_settling", "label": "How smooth has your transition into AceVector felt?"},
                {"key": "friction_area", "label": "Which area needs the most improvement?", "type": "select", "options": ["Systems & Access", "Documentation", "Cross-functional Clarity", "Training Pace", "None so far"]},
            ],
        },
        {
            "feedback_type": "manager",
            "title": "Manager Interaction Feedback",
            "description": "Reflect on clarity of expectations, feedback cadence, and manager support.",
            "questions": [
                {"key": "expectations_clear", "label": "Are your 30 / 60 / 90-day role expectations clear?"},
                {"key": "checkin_quality", "label": "How helpful are your 1:1 conversations with your manager?"},
            ],
        },
        {
            "feedback_type": "buddy",
            "title": "Buddy Interaction Feedback",
            "description": "Tell us how well buddy pairing is supporting your day-to-day ramp-up.",
            "questions": [
                {"key": "buddy_accessibility", "label": "How easy is it to reach your buddy with quick questions?"},
                {"key": "buddy_context", "label": "Has your buddy helped you navigate team culture and tools?"},
            ],
        },
        {
            "feedback_type": "learning",
            "title": "Learning Experience Feedback",
            "description": "Rate relevance, pacing, and practical usefulness of onboarding training.",
            "questions": [
                {"key": "content_relevance", "label": "How relevant are the learning modules to your daily role?"},
                {"key": "pacing", "label": "Is the onboarding learning pace manageable?"},
            ],
        },
    ]

    return {
        "forms": forms,
        "submissions": [
            {
                "id": r.id,
                "feedback_type": r.feedback_type,
                "survey_stage": r.survey_stage,
                "satisfaction_score": r.satisfaction_score,
                "clarity_score": r.clarity_score,
                "comment": r.comment,
                "is_confidential": r.is_confidential,
                "submitted_at": r.submitted_at,
            }
            for r in records
        ],
    }


def submit_feedback(db: Session, profile: OnboardingProfile, payload: dict) -> dict:
    rec = FeedbackSurvey(
        employee_id=profile.employee_id,
        feedback_type=payload["feedback_type"],
        survey_stage=payload["feedback_type"],
        satisfaction_score=payload["satisfaction_score"],
        clarity_score=payload["clarity_score"],
        comment=payload.get("comment"),
        responses_json=json.dumps(payload.get("responses") or {}),
        is_confidential=True,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {
        "id": rec.id,
        "feedback_type": rec.feedback_type,
        "survey_stage": rec.survey_stage,
        "satisfaction_score": rec.satisfaction_score,
        "clarity_score": rec.clarity_score,
        "comment": rec.comment,
        "is_confidential": rec.is_confidential,
        "submitted_at": rec.submitted_at,
    }


def get_surveys_payload(db: Session, profile: OnboardingProfile) -> dict:
    days_elapsed = max(0, (date.today() - profile.start_date).days)
    submissions = {
        r.survey_stage: r
        for r in db.scalars(
            select(FeedbackSurvey).where(
                FeedbackSurvey.employee_id == profile.employee_id,
                FeedbackSurvey.survey_stage.in_(["survey_30", "survey_90"]),
            )
        ).all()
    }

    surveys = [
        {
            "survey_stage": "survey_30",
            "title": "30-Day Experience Survey",
            "description": "Confidential milestone check capturing early role clarity, systems readiness, and team welcome.",
            "unlock_day": 15,
            "days_elapsed": days_elapsed,
            "completed": "survey_30" in submissions,
            "submitted_at": submissions["survey_30"].submitted_at if "survey_30" in submissions else None,
            "questions": [
                {"key": "role_alignment", "label": "Does your day-to-day role match what was discussed during hiring?"},
                {"key": "cross_team_understanding", "label": "How well do you understand cross-functional workflows?"},
                {"key": "biggest_win", "label": "What has been your biggest highlight in your first 30 days?", "type": "text"},
            ],
        },
        {
            "survey_stage": "survey_90",
            "title": "90-Day Experience Survey",
            "description": "End-of-onboarding reflection powering continuous improvements in AV Elevate's Onboarding Memory.",
            "unlock_day": 60,
            "days_elapsed": days_elapsed,
            "completed": "survey_90" in submissions,
            "submitted_at": submissions["survey_90"].submitted_at if "survey_90" in submissions else None,
            "questions": [
                {"key": "confidence_level", "label": "How confident do you feel owning core responsibilities independently?"},
                {"key": "growth_path", "label": "Do you have clear growth priorities for the next 6–12 months?"},
                {"key": "program_improvement", "label": "One change that would make onboarding better for the next joiner:", "type": "text"},
            ],
        },
    ]
    return {"surveys": surveys}


def submit_survey(db: Session, profile: OnboardingProfile, survey_stage: str, payload: dict) -> dict:
    if survey_stage not in ("survey_30", "survey_90"):
        raise HTTPException(status_code=400, detail="Invalid survey stage. Use survey_30 or survey_90.")

    rec = FeedbackSurvey(
        employee_id=profile.employee_id,
        feedback_type=survey_stage,
        survey_stage=survey_stage,
        satisfaction_score=payload["satisfaction_score"],
        clarity_score=payload["clarity_score"],
        comment=payload.get("comment"),
        responses_json=json.dumps(payload.get("responses") or {}),
        is_confidential=True,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {
        "id": rec.id,
        "feedback_type": rec.feedback_type,
        "survey_stage": rec.survey_stage,
        "satisfaction_score": rec.satisfaction_score,
        "clarity_score": rec.clarity_score,
        "comment": rec.comment,
        "is_confidential": rec.is_confidential,
        "submitted_at": rec.submitted_at,
    }


def get_development_payload(db: Session, profile: OnboardingProfile) -> dict:
    goals = db.scalars(
        select(Goal).where(Goal.profile_id == profile.id).order_by(Goal.id)
    ).all()
    avg_pct = round(sum(g.progress_percent for g in goals) / len(goals)) if goals else 0

    resources = list_learning_resources(db, profile)
    recommended = [
        {
            "id": r["id"],
            "title": r["title"],
            "category": r["category"],
            "duration_minutes": r["duration_minutes"],
            "progress_status": r["progress_status"],
        }
        for r in resources
        if r["progress_status"] != "completed"
    ][:4]

    return {
        "employee_name": profile.employee.full_name,
        "designation": profile.employee.designation,
        "department": profile.employee.department.name,
        "average_progress": avg_pct,
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "description": g.description,
                "goal_type": g.goal_type,
                "phase": g.phase.value,
                "phase_label": PHASE_META[g.phase][0],
                "status": g.status.value,
                "status_label": STATUS_LABELS.get(g.status, g.status.value.upper()),
                "progress_percent": g.progress_percent,
                "target_date": g.target_date,
                "self_reflection": g.self_reflection,
                "discussion_notes": g.discussion_notes,
                "employee_editable": g.employee_editable,
            }
            for g in goals
        ],
        "recommended_learning": recommended,
    }


def create_goal(db: Session, profile: OnboardingProfile, payload: dict) -> dict:
    goal = Goal(
        profile_id=profile.id,
        title=payload["title"],
        description=payload.get("description"),
        goal_type=payload["goal_type"],
        phase=OnboardingPhase(payload["phase"]),
        created_by_id=profile.employee_id,
        status=TaskStatus.PENDING,
        progress_percent=0,
        target_date=payload.get("target_date"),
        employee_editable=True,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {
        "id": goal.id,
        "title": goal.title,
        "description": goal.description,
        "goal_type": goal.goal_type,
        "phase": goal.phase.value,
        "phase_label": PHASE_META[goal.phase][0],
        "status": goal.status.value,
        "status_label": STATUS_LABELS.get(goal.status, goal.status.value.upper()),
        "progress_percent": goal.progress_percent,
        "target_date": goal.target_date,
        "self_reflection": goal.self_reflection,
        "discussion_notes": goal.discussion_notes,
        "employee_editable": goal.employee_editable,
    }


def update_goal(db: Session, profile: OnboardingProfile, goal_id: int, payload: dict) -> dict:
    goal = db.scalar(
        select(Goal).where(Goal.id == goal_id, Goal.profile_id == profile.id)
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Development goal not found for this employee.")
    if not goal.employee_editable:
        raise HTTPException(status_code=403, detail="This goal is locked by your manager.")

    if payload.get("status") is not None:
        goal.status = STATUS_INPUT_MAP[payload["status"]]
        if goal.status == TaskStatus.COMPLETED:
            goal.progress_percent = 100
    if payload.get("progress_percent") is not None:
        goal.progress_percent = payload["progress_percent"]
        if goal.progress_percent == 100:
            goal.status = TaskStatus.COMPLETED
        elif goal.progress_percent > 0 and goal.status == TaskStatus.PENDING:
            goal.status = TaskStatus.IN_PROGRESS
    if "self_reflection" in payload and payload["self_reflection"] is not None:
        goal.self_reflection = payload["self_reflection"]
    if "discussion_notes" in payload and payload["discussion_notes"] is not None:
        goal.discussion_notes = payload["discussion_notes"]

    db.commit()
    db.refresh(goal)
    return {
        "id": goal.id,
        "title": goal.title,
        "description": goal.description,
        "goal_type": goal.goal_type,
        "phase": goal.phase.value,
        "phase_label": PHASE_META[goal.phase][0],
        "status": goal.status.value,
        "status_label": STATUS_LABELS.get(goal.status, goal.status.value.upper()),
        "progress_percent": goal.progress_percent,
        "target_date": goal.target_date,
        "self_reflection": goal.self_reflection,
        "discussion_notes": goal.discussion_notes,
        "employee_editable": goal.employee_editable,
    }


def get_copilot_context_payload(db: Session, profile: OnboardingProfile) -> dict:
    """Integration-ready context payload for Phase 5 Gemini + RAG Copilot.

    Returns NO fake AI responses — only authorised live database context,
    relevant policy metadata, and explicit Phase 5 integration status.
    """
    overview = get_overview_payload(db, profile)
    resources = list_learning_resources(db, profile)
    suggested_questions = [
        "What should I focus on this week?",
        "Which mandatory policies or trainings do I still need to finish?",
        "Who should I reach out to for role shadowing?",
        "How should I prepare for my upcoming milestone review?",
    ]
    return {
        "ai_status": "active",
        "ai_status_message": (
            "Live Gemini API and FAISS RAG retrieval are active via /api/v1/copilot/chat."
        ),
        "employee_context": overview["profile"],
        "stats": overview["stats"],
        "next_milestone": overview["next_milestone"],
        "recommended_actions": overview["recommendations"],
        "relevant_resources": [
            {
                "id": r["id"],
                "title": r["title"],
                "category": r["category"],
                "progress_status": r["progress_status"],
                "is_mandatory": r["is_mandatory"],
            }
            for r in resources[:5]
        ],
        "suggested_questions": suggested_questions,
        "conversations": [],
    }
