"""Permission-ready business logic for the Phase 3 Hiring Manager workspace.

Every query enforces manager-to-direct-report scoping via `_assert_assigned`
so Phase 4 JWT authentication can inject `current_user.id` directly.
"""

from datetime import date, datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Goal,
    HealthIndicator,
    Intervention,
    InterventionStatus,
    Milestone,
    NudgeStatus,
    OnboardingPhase,
    OnboardingProfile,
    OnboardingTask,
    OwnerType,
    PerformanceReview,
    ReviewType,
    ShadowingSession,
    SmartNudge,
    TaskStatus,
    User,
    UserRole,
)
from app.services import employee_service as emp_svc


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def list_managers_directory(db: Session) -> list[dict]:
    """Return all users who currently manage at least one onboarding profile (incl. HR head Sonal)."""
    manager_ids = set(
        db.scalars(select(OnboardingProfile.manager_id).where(OnboardingProfile.manager_id.is_not(None))).all()
    )
    users = db.scalars(
        select(User).where(User.id.in_(manager_ids)).order_by(User.full_name)
    ).all() if manager_ids else []

    items = []
    for u in users:
        count = db.scalar(
            select(func.count(OnboardingProfile.id)).where(OnboardingProfile.manager_id == u.id)
        ) or 0
        items.append(
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "designation": u.designation,
                "department": u.department.name,
                "role": u.role.value,
                "assigned_count": count,
            }
        )
    return items


def _get_manager(db: Session, manager_id: int) -> User:
    manager = db.scalar(select(User).where(User.id == manager_id))
    if not manager:
        raise HTTPException(status_code=404, detail=f"Manager not found (id={manager_id}).")
    return manager


def _get_assigned_profiles(db: Session, manager_id: int) -> list[OnboardingProfile]:
    _get_manager(db, manager_id)
    return db.scalars(
        select(OnboardingProfile)
        .where(OnboardingProfile.manager_id == manager_id)
        .order_by(OnboardingProfile.id)
    ).all()


def _assert_assigned(db: Session, manager_id: int, employee_id: int) -> OnboardingProfile:
    profile = db.scalar(
        select(OnboardingProfile).where(OnboardingProfile.employee_id == employee_id)
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Employee onboarding profile not found.")
    if profile.manager_id != manager_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Managers can only access employees assigned directly to them.",
        )
    return profile


def list_buddy_candidates(db: Session) -> list[dict]:
    users = db.scalars(select(User).order_by(User.full_name)).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "designation": u.designation,
            "department": u.department.name,
            "role": u.role.value,
            "email": u.email,
        }
        for u in users
    ]


def _serialize_team_member(db: Session, profile: OnboardingProfile) -> dict:
    tasks = db.scalars(
        select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)
    ).all()
    milestones = emp_svc.get_milestones_for_profile(db, profile)
    today = date.today()
    pending_tasks = [t for t in tasks if t.status != TaskStatus.COMPLETED]
    manager_pending = [t for t in pending_tasks if t.owner_type == OwnerType.MANAGER]
    overdue = [t for t in pending_tasks if t.due_date and t.due_date < today]
    next_ms = next((m for m in milestones if m["status"] != "completed"), None)

    attention_reasons = []
    if profile.manager_feedback_pending:
        attention_reasons.append("Manager feedback pending")
    if overdue:
        attention_reasons.append(f"{len(overdue)} overdue activit{'y' if len(overdue) == 1 else 'ies'}")
    if any("POSH" in t.title for t in pending_tasks):
        attention_reasons.append("Mandatory POSH training pending")
    if next_ms and next_ms["target_day"] == 90 and profile.progress_percent >= 85:
        attention_reasons.append("90-day milestone review approaching")
    if not profile.buddy_id:
        attention_reasons.append("Buddy not assigned")

    return {
        "employee_id": profile.employee_id,
        "profile_id": profile.id,
        "full_name": profile.employee.full_name,
        "email": profile.employee.email,
        "designation": profile.employee.designation,
        "department": profile.employee.department.name,
        "progress_percent": profile.progress_percent,
        "current_phase": profile.current_phase.value,
        "current_phase_label": emp_svc.PHASE_META[profile.current_phase][0],
        "health_status": profile.health_status.value,
        "scenario_summary": profile.scenario_summary,
        "manager_feedback_pending": profile.manager_feedback_pending,
        "buddy": emp_svc.serialize_contact(profile.buddy, "buddy"),
        "pending_tasks_count": len(pending_tasks),
        "manager_pending_count": len(manager_pending),
        "overdue_tasks_count": len(overdue),
        "next_milestone": next_ms,
        "attention_reasons": attention_reasons,
        "needs_attention": len(attention_reasons) > 0,
    }


def _serialize_nudge(db: Session, n: SmartNudge, user_map: dict[int, str], profile_map: dict[int, OnboardingProfile]) -> dict:
    p = profile_map.get(n.profile_id)
    return {
        "id": n.id,
        "profile_id": n.profile_id,
        "employee_id": p.employee_id if p else None,
        "employee_name": p.employee.full_name if p else None,
        "department": p.employee.department.name if p else None,
        "task_id": n.task_id,
        "friction_type": n.friction_type,
        "title": n.title,
        "message": n.message,
        "owner_type": n.owner_type.value,
        "responsible_owner_id": n.responsible_owner_id,
        "responsible_owner_name": user_map.get(n.responsible_owner_id) if n.responsible_owner_id else None,
        "severity": n.severity.value,
        "status": n.status.value,
        "created_at": n.created_at,
        "resolved_at": n.resolved_at,
    }


def serialize_intervention(
    i: Intervention,
    user_map: dict[int, str],
    profile_map: dict[int, OnboardingProfile],
) -> dict:
    p = profile_map.get(i.profile_id) if i.profile_id else None
    return {
        "id": i.id,
        "profile_id": i.profile_id,
        "employee_id": p.employee_id if p else None,
        "employee_name": p.employee.full_name if p else None,
        "department": p.employee.department.name if p else None,
        "nudge_id": i.nudge_id,
        "problem_summary": i.problem_summary,
        "context_investigation": i.context_investigation,
        "owner_type": i.owner_type.value,
        "owner_user_id": i.owner_user_id,
        "owner_name": user_map.get(i.owner_user_id) if i.owner_user_id else None,
        "recommended_action": i.recommended_action,
        "requires_approval": i.requires_approval,
        "status": i.status.value,
        "approved_by_name": user_map.get(i.approved_by_id) if i.approved_by_id else None,
        "approved_at": i.approved_at,
        "executed_at": i.executed_at,
        "resolution_notes": i.resolution_notes,
        "created_at": i.created_at,
    }


def get_manager_overview(db: Session, manager_id: int) -> dict:
    manager = _get_manager(db, manager_id)
    profiles = _get_assigned_profiles(db, manager_id)
    team = [_serialize_team_member(db, p) for p in profiles]
    profile_ids = [p.id for p in profiles]
    profile_map = {p.id: p for p in profiles}
    user_map = emp_svc._load_user_names(db)

    avg_progress = round(sum(t["progress_percent"] for t in team) / len(team)) if team else 0
    pending_mgr_tasks = sum(t["manager_pending_count"] for t in team)
    overdue_count = sum(t["overdue_tasks_count"] for t in team)
    attention_team = [t for t in team if t["needs_attention"]]

    upcoming_milestones = [
        {**t["next_milestone"], "employee_name": t["full_name"], "employee_id": t["employee_id"]}
        for t in team
        if t["next_milestone"]
    ]
    upcoming_milestones.sort(key=lambda m: m.get("due_date") or date.max)

    recent_completed = db.scalars(
        select(OnboardingTask)
        .where(
            OnboardingTask.profile_id.in_(profile_ids),
            OnboardingTask.status == TaskStatus.COMPLETED,
        )
        .order_by(OnboardingTask.completed_at.desc())
        .limit(6)
    ).all() if profile_ids else []

    recent_updates = [
        {
            "task_id": t.id,
            "employee_name": profile_map[t.profile_id].employee.full_name,
            "employee_id": profile_map[t.profile_id].employee_id,
            "title": t.title,
            "phase_label": emp_svc.PHASE_META[t.phase][0],
            "completed_at": t.completed_at,
        }
        for t in recent_completed
    ]

    nudges = db.scalars(
        select(SmartNudge)
        .where(SmartNudge.profile_id.in_(profile_ids))
        .order_by(SmartNudge.created_at.desc())
    ).all() if profile_ids else []

    interventions = db.scalars(
        select(Intervention)
        .where(Intervention.profile_id.in_(profile_ids))
        .order_by(Intervention.created_at.desc())
    ).all() if profile_ids else []

    return {
        "manager": {
            "id": manager.id,
            "full_name": manager.full_name,
            "email": manager.email,
            "designation": manager.designation,
            "department": manager.department.name,
            "role": manager.role.value,
        },
        "stats": {
            "assigned_employees": len(team),
            "avg_progress": avg_progress,
            "pending_manager_tasks": pending_mgr_tasks,
            "overdue_activities": overdue_count,
            "employees_needing_attention": len(attention_team),
            "open_nudges": sum(1 for n in nudges if n.status == NudgeStatus.OPEN),
            "awaiting_approval": sum(1 for i in interventions if i.status == InterventionStatus.AWAITING_APPROVAL),
        },
        "team": team,
        "upcoming_milestones": upcoming_milestones,
        "recent_updates": recent_updates,
        "nudges": [_serialize_nudge(db, n, user_map, profile_map) for n in nudges],
        "interventions": [serialize_intervention(i, user_map, profile_map) for i in interventions],
    }


def get_assigned_employee_detail(db: Session, manager_id: int, employee_id: int) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    phases = emp_svc.get_phases_payload(db, profile)
    dev = emp_svc.get_development_payload(db, profile)
    people = emp_svc.get_people_payload(db, profile)
    user_map = emp_svc._load_user_names(db)
    profile_map = {profile.id: profile}

    reviews = db.scalars(
        select(PerformanceReview)
        .where(PerformanceReview.profile_id == profile.id)
        .order_by(PerformanceReview.id.desc())
    ).all()

    nudges = db.scalars(
        select(SmartNudge).where(SmartNudge.profile_id == profile.id).order_by(SmartNudge.created_at.desc())
    ).all()

    interventions = db.scalars(
        select(Intervention).where(Intervention.profile_id == profile.id).order_by(Intervention.created_at.desc())
    ).all()

    return {
        "profile": emp_svc.serialize_profile(profile),
        "phases": phases,
        "development": dev,
        "buddy": people["buddy"],
        "shadowing_sessions": people["shadowing_contacts"],
        "reviews": [
            {
                "id": r.id,
                "review_type": r.review_type.value,
                "status": r.status,
                "rating": r.rating,
                "summary": r.summary,
                "reviewer_name": user_map.get(r.reviewer_id) if r.reviewer_id else None,
                "submitted_at": r.submitted_at,
            }
            for r in reviews
        ],
        "nudges": [_serialize_nudge(db, n, user_map, profile_map) for n in nudges],
        "interventions": [serialize_intervention(i, user_map, profile_map) for i in interventions],
    }


def update_manager_task(db: Session, manager_id: int, employee_id: int, task_id: int, status_raw: str) -> dict:
    """Strictly permits managers to update MANAGER-owned tasks for assigned employees."""
    profile = _assert_assigned(db, manager_id, employee_id)
    task = db.scalar(
        select(OnboardingTask).where(
            OnboardingTask.id == task_id,
            OnboardingTask.profile_id == profile.id,
        )
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found for this employee.")

    if task.owner_type != OwnerType.MANAGER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This task is owned by {task.owner_type.value.upper()} and cannot be modified by the hiring manager.",
        )

    new_status = emp_svc.STATUS_INPUT_MAP.get(status_raw)
    if not new_status:
        raise HTTPException(status_code=400, detail="Invalid task status.")

    task.status = new_status
    task.completed_at = _utcnow() if new_status == TaskStatus.COMPLETED else None
    db.flush()

    # Cross-dashboard intelligence sync: if feedback task completes, clear pending flag & resolve nudge!
    if "feedback" in task.title.lower() or "role alignment" in task.title.lower():
        if new_status == TaskStatus.COMPLETED:
            profile.manager_feedback_pending = False
            if profile.health_status == HealthIndicator.WATCH:
                profile.health_status = HealthIndicator.ON_TRACK
            open_nudges = db.scalars(
                select(SmartNudge).where(
                    SmartNudge.profile_id == profile.id,
                    SmartNudge.friction_type == "missing_manager_feedback",
                    SmartNudge.status != NudgeStatus.RESOLVED,
                )
            ).all()
            for n in open_nudges:
                n.status = NudgeStatus.RESOLVED
                n.resolved_at = _utcnow()
        else:
            profile.manager_feedback_pending = True

    pct, completed, total = emp_svc.recalculate_profile_progress(db, profile)
    db.commit()
    from app.services.nudge_engine import evaluate_profile_nudges
    evaluate_profile_nudges(db, profile.id, actor_user_id=manager_id, trigger="manager_task_update")
    db.refresh(task)

    all_tasks = db.scalars(select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)).all()
    task_map = {t.id: t for t in all_tasks}
    user_map = emp_svc._load_user_names(db)

    return {
        "task": emp_svc.serialize_task(task, task_map, user_map),
        "overall_progress_percent": pct,
        "completed_tasks": completed,
        "total_tasks": total,
        "manager_feedback_pending": profile.manager_feedback_pending,
        "health_status": profile.health_status.value,
    }


def create_manager_goal(db: Session, manager_id: int, employee_id: int, payload: dict) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    goal = Goal(
        profile_id=profile.id,
        title=payload["title"],
        description=payload.get("description"),
        goal_type=payload["goal_type"],
        phase=OnboardingPhase(payload["phase"]),
        created_by_id=manager_id,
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
        "phase_label": emp_svc.PHASE_META[goal.phase][0],
        "status": goal.status.value,
        "status_label": emp_svc.STATUS_LABELS.get(goal.status, goal.status.value.upper()),
        "progress_percent": goal.progress_percent,
        "target_date": goal.target_date,
        "self_reflection": goal.self_reflection,
        "discussion_notes": goal.discussion_notes,
        "employee_editable": goal.employee_editable,
    }


def update_manager_goal(db: Session, manager_id: int, employee_id: int, goal_id: int, payload: dict) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.profile_id == profile.id))
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    if payload.get("status") is not None:
        goal.status = emp_svc.STATUS_INPUT_MAP[payload["status"]]
        if goal.status == TaskStatus.COMPLETED:
            goal.progress_percent = 100
    if payload.get("progress_percent") is not None:
        goal.progress_percent = payload["progress_percent"]
    if payload.get("discussion_notes") is not None:
        goal.discussion_notes = payload["discussion_notes"]
    db.commit()
    db.refresh(goal)
    return {
        "id": goal.id,
        "title": goal.title,
        "goal_type": goal.goal_type,
        "phase": goal.phase.value,
        "status": goal.status.value,
        "progress_percent": goal.progress_percent,
        "discussion_notes": goal.discussion_notes,
    }


def assign_buddy(db: Session, manager_id: int, employee_id: int, buddy_id: int) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    buddy = db.scalar(select(User).where(User.id == buddy_id))
    if not buddy:
        raise HTTPException(status_code=404, detail="Selected buddy user not found.")
    if buddy.id == employee_id:
        raise HTTPException(status_code=400, detail="An employee cannot be their own buddy.")
    profile.buddy_id = buddy.id
    db.commit()
    from app.services.nudge_engine import evaluate_profile_nudges
    evaluate_profile_nudges(db, profile.id, actor_user_id=manager_id, trigger="buddy_assignment")
    db.refresh(profile)
    return {"employee_id": employee_id, "buddy": emp_svc.serialize_contact(buddy, "buddy")}


def create_shadowing(db: Session, manager_id: int, employee_id: int, payload: dict) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    session = ShadowingSession(
        profile_id=profile.id,
        mentor_name=payload["mentor_name"],
        topic=payload["topic"],
        scheduled_date=payload.get("scheduled_date"),
        notes=payload.get("notes"),
        status=TaskStatus.PENDING,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "id": session.id,
        "mentor_name": session.mentor_name,
        "topic": session.topic,
        "scheduled_date": session.scheduled_date,
        "status": session.status.value,
        "notes": session.notes,
    }


def update_shadowing(db: Session, manager_id: int, employee_id: int, session_id: int, payload: dict) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    session = db.scalar(
        select(ShadowingSession).where(
            ShadowingSession.id == session_id,
            ShadowingSession.profile_id == profile.id,
        )
    )
    if not session:
        raise HTTPException(status_code=404, detail="Shadowing session not found.")
    if payload.get("status") is not None:
        session.status = emp_svc.STATUS_INPUT_MAP[payload["status"]]
    if payload.get("scheduled_date") is not None:
        session.scheduled_date = payload["scheduled_date"]
    if payload.get("notes") is not None:
        session.notes = payload["notes"]
    db.commit()
    db.refresh(session)
    return {
        "id": session.id,
        "mentor_name": session.mentor_name,
        "topic": session.topic,
        "scheduled_date": session.scheduled_date,
        "status": session.status.value,
        "notes": session.notes,
    }


def add_manager_observation(db: Session, manager_id: int, employee_id: int, payload: dict) -> dict:
    profile = _assert_assigned(db, manager_id, employee_id)
    review_type = ReviewType.DAY_90 if payload["review_type"] == "day_90" else ReviewType.DAY_30
    review = PerformanceReview(
        profile_id=profile.id,
        reviewer_id=manager_id,
        review_type=review_type,
        status="submitted",
        rating=payload.get("rating"),
        summary=payload["observation"],
        submitted_at=_utcnow(),
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return {
        "id": review.id,
        "review_type": review.review_type.value,
        "status": review.status,
        "rating": review.rating,
        "summary": review.summary,
        "submitted_at": review.submitted_at,
    }


def decide_intervention(
    db: Session,
    intervention_id: int,
    payload: dict,
    restrict_to_manager_id: int | None = None,
) -> dict:
    intervention = db.scalar(select(Intervention).where(Intervention.id == intervention_id))
    if not intervention:
        raise HTTPException(status_code=404, detail="Intervention not found.")

    if restrict_to_manager_id is not None and intervention.profile_id:
        profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.id == intervention.profile_id))
        if not profile or profile.manager_id != restrict_to_manager_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Managers may only act on interventions for their assigned employees.",
            )

    action = payload["action"]
    actor_id = payload.get("actor_user_id") or restrict_to_manager_id

    if payload.get("owner_user_id") is not None:
        owner_exists = db.scalar(select(User).where(User.id == payload["owner_user_id"]))
        if not owner_exists:
            raise HTTPException(status_code=404, detail="Assigned owner not found.")
        intervention.owner_user_id = owner_exists.id

    if action == "approve":
        intervention.status = InterventionStatus.APPROVED
        intervention.approved_by_id = actor_id
        intervention.approved_at = _utcnow()
    elif action == "reject":
        intervention.status = InterventionStatus.REJECTED
        intervention.approved_by_id = actor_id
        intervention.approved_at = _utcnow()
    elif action == "execute":
        if intervention.status not in (InterventionStatus.APPROVED, InterventionStatus.EXECUTED):
            raise HTTPException(status_code=400, detail="Approve the intervention before marking it executed.")
        intervention.status = InterventionStatus.EXECUTED
        intervention.executed_at = _utcnow()
    elif action == "resolve":
        intervention.status = InterventionStatus.RESOLVED
        if not intervention.executed_at:
            intervention.executed_at = _utcnow()
        if intervention.nudge_id:
            nudge = db.scalar(select(SmartNudge).where(SmartNudge.id == intervention.nudge_id))
            if nudge:
                nudge.status = NudgeStatus.RESOLVED
                nudge.resolved_at = _utcnow()

    if payload.get("resolution_notes") is not None:
        intervention.resolution_notes = payload["resolution_notes"]

    db.commit()
    db.refresh(intervention)

    profiles = db.scalars(select(OnboardingProfile)).all()
    profile_map = {p.id: p for p in profiles}
    user_map = emp_svc._load_user_names(db)
    return serialize_intervention(intervention, user_map, profile_map)


def update_nudge_status(db: Session, manager_id: int, nudge_id: int, status_raw: str) -> dict:
    nudge = db.scalar(select(SmartNudge).where(SmartNudge.id == nudge_id))
    if not nudge:
        raise HTTPException(status_code=404, detail="Smart nudge not found.")
    profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.id == nudge.profile_id))
    if not profile or profile.manager_id != manager_id:
        raise HTTPException(status_code=403, detail="Not authorised to modify this nudge.")

    nudge.status = NudgeStatus(status_raw)
    nudge.resolved_at = _utcnow() if nudge.status == NudgeStatus.RESOLVED else None
    db.commit()
    db.refresh(nudge)
    return _serialize_nudge(db, nudge, emp_svc._load_user_names(db), {profile.id: profile})
