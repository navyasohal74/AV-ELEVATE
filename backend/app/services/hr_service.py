"""Organisation-wide HR intelligence service for Phase 3.

All analytics are strictly computed from live SQLite records.
Historical time-series trends are NOT fabricated.
"""

from collections import defaultdict
from datetime import date
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    FeedbackSurvey,
    Intervention,
    InterventionStatus,
    Milestone,
    OnboardingPhase,
    OnboardingProfile,
    OnboardingTask,
    OwnerType,
    SmartNudge,
    TaskStatus,
    User,
)
from app.services import employee_service as emp_svc
from app.services.manager_service import serialize_intervention


def _build_directory_row(db: Session, p: OnboardingProfile) -> dict:
    tasks = db.scalars(select(OnboardingTask).where(OnboardingTask.profile_id == p.id)).all()
    milestones = emp_svc.get_milestones_for_profile(db, p)
    today = date.today()
    pending_tasks = [t for t in tasks if t.status != TaskStatus.COMPLETED]
    overdue = [t for t in pending_tasks if t.due_date and t.due_date < today]
    next_ms = next((m for m in milestones if m["status"] != "completed"), None)
    return {
        "employee_id": p.employee_id,
        "profile_id": p.id,
        "full_name": p.employee.full_name,
        "email": p.employee.email,
        "department": p.employee.department.name,
        "designation": p.employee.designation,
        "manager_name": p.manager.full_name if p.manager else "Unassigned",
        "buddy_name": p.buddy.full_name if p.buddy else "Unassigned",
        "progress_percent": p.progress_percent,
        "current_phase": p.current_phase.value,
        "current_phase_label": emp_svc.PHASE_META[p.current_phase][0],
        "pending_tasks_count": len(pending_tasks),
        "overdue_tasks_count": len(overdue),
        "next_milestone": next_ms,
        "health_status": p.health_status.value,
        "manager_feedback_pending": p.manager_feedback_pending,
        "scenario_summary": p.scenario_summary,
        "start_date": p.start_date,
    }


def _active_profiles(db: Session) -> list[OnboardingProfile]:
    return [
        p
        for p in db.scalars(select(OnboardingProfile)).all()
        if p.employee and p.employee.account_status != "archived"
    ]


def get_hr_directory(
    db: Session,
    search: str | None = None,
    department: str | None = None,
    phase: str | None = None,
    health: str | None = None,
    sort_by: str = "full_name",
    sort_dir: str = "asc",
) -> list[dict]:
    profiles = _active_profiles(db)
    rows = [_build_directory_row(db, p) for p in profiles]

    if search:
        q = search.lower().strip()
        rows = [
            r for r in rows
            if q in f"{r['full_name']} {r['designation']} {r['department']} {r['manager_name']}".lower()
        ]
    if department and department != "all":
        rows = [r for r in rows if r["department"] == department]
    if phase and phase != "all":
        rows = [r for r in rows if r["current_phase"] == phase]
    if health and health != "all":
        rows = [r for r in rows if r["health_status"] == health]

    valid_sort = {"full_name", "department", "progress_percent", "pending_tasks_count", "overdue_tasks_count"}
    key_name = sort_by if sort_by in valid_sort else "full_name"
    rows.sort(key=lambda r: r[key_name], reverse=(sort_dir == "desc"))
    return rows


def get_hr_analytics(db: Session) -> dict:
    profiles = _active_profiles(db)
    active_p_ids = {p.id for p in profiles}
    all_tasks = [t for t in db.scalars(select(OnboardingTask)).all() if t.profile_id in active_p_ids]

    dept_buckets: dict[str, list[int]] = defaultdict(list)
    for p in profiles:
        dept_buckets[p.employee.department.name].append(p.progress_percent)

    department_analytics = [
        {
            "department": dept,
            "employees": len(vals),
            "avg_completion": round(sum(vals) / len(vals)) if vals else 0,
        }
        for dept, vals in sorted(dept_buckets.items())
    ]

    phase_analytics = []
    for phase_enum in (OnboardingPhase.PRE_JOINING, OnboardingPhase.DAY_1_30, OnboardingPhase.DAY_30_90):
        ptasks = [t for t in all_tasks if t.phase == phase_enum]
        done = sum(1 for t in ptasks if t.status == TaskStatus.COMPLETED)
        in_prog = sum(1 for t in ptasks if t.status == TaskStatus.IN_PROGRESS)
        pending = len(ptasks) - done - in_prog
        phase_analytics.append(
            {
                "phase": phase_enum.value,
                "label": emp_svc.PHASE_META[phase_enum][0],
                "total_tasks": len(ptasks),
                "completed": done,
                "in_progress": in_prog,
                "pending": pending,
                "completion_percent": round((done / len(ptasks)) * 100) if ptasks else 0,
            }
        )

    status_counts = {
        "COMPLETED": sum(1 for t in all_tasks if t.status == TaskStatus.COMPLETED),
        "IN PROGRESS": sum(1 for t in all_tasks if t.status == TaskStatus.IN_PROGRESS),
        "NOT STARTED": sum(1 for t in all_tasks if t.status == TaskStatus.PENDING),
    }
    task_status_distribution = [
        {"status": k, "count": v} for k, v in status_counts.items()
    ]

    employee_comparison = [
        {
            "name": p.employee.full_name,
            "department": p.employee.department.name,
            "progress": p.progress_percent,
        }
        for p in sorted(profiles, key=lambda x: x.progress_percent, reverse=True)
    ]

    return {
        "data_note": "Current snapshot derived strictly from live SQLite records (5 seeded new joiners). Historical trend charts are intentionally empty until multi-period snapshots are collected.",
        "department_analytics": department_analytics,
        "phase_analytics": phase_analytics,
        "task_status_distribution": task_status_distribution,
        "employee_comparison": employee_comparison,
        "historical_trends": [],
    }


def get_hr_health_indicators(db: Session) -> dict:
    """Transparent rule-based health monitoring showing underlying evidence behind every alert."""
    profiles = _active_profiles(db)
    today = date.today()
    alerts: list[dict] = []

    for p in profiles:
        tasks = db.scalars(select(OnboardingTask).where(OnboardingTask.profile_id == p.id)).all()
        milestones = db.scalars(select(Milestone).where(Milestone.profile_id == p.id)).all()
        pending_tasks = [t for t in tasks if t.status != TaskStatus.COMPLETED]
        overdue = [t for t in pending_tasks if t.due_date and t.due_date < today]

        if overdue:
            alerts.append(
                {
                    "employee_id": p.employee_id,
                    "employee_name": p.employee.full_name,
                    "department": p.employee.department.name,
                    "category": "Delayed Activities",
                    "severity": "high" if len(overdue) >= 2 else "medium",
                    "owner_type": overdue[0].owner_type.value,
                    "summary": f"{len(overdue)} task(s) past target deadline.",
                    "evidence": [f"{t.title} (due {t.due_date}, owner: {t.owner_type.value})" for t in overdue[:4]],
                }
            )

        missed_ms = [m for m in milestones if m.status != TaskStatus.COMPLETED and m.due_date and m.due_date < today]
        if missed_ms:
            alerts.append(
                {
                    "employee_id": p.employee_id,
                    "employee_name": p.employee.full_name,
                    "department": p.employee.department.name,
                    "category": "Missed Milestones",
                    "severity": "high",
                    "owner_type": "manager",
                    "summary": f"{len(missed_ms)} milestone checkpoint(s) past due date.",
                    "evidence": [f"{m.title} (target Day {m.target_day}, due {m.due_date})" for m in missed_ms],
                }
            )

        if p.manager_feedback_pending:
            alerts.append(
                {
                    "employee_id": p.employee_id,
                    "employee_name": p.employee.full_name,
                    "department": p.employee.department.name,
                    "category": "Missing Feedback",
                    "severity": "high",
                    "owner_type": "manager",
                    "summary": "Manager feedback pending after completed training.",
                    "evidence": [f"Manager: {p.manager.full_name if p.manager else 'Unassigned'}", p.scenario_summary or "Feedback flag active on profile."],
                }
            )

        if not p.buddy_id:
            alerts.append(
                {
                    "employee_id": p.employee_id,
                    "employee_name": p.employee.full_name,
                    "department": p.employee.department.name,
                    "category": "Missing Buddy Assignment",
                    "severity": "medium",
                    "owner_type": "manager",
                    "summary": "No onboarding buddy assigned yet.",
                    "evidence": ["onboarding_profiles.buddy_id is null"],
                }
            )

        posh_pending = [t for t in pending_tasks if "POSH" in t.title]
        if posh_pending:
            alerts.append(
                {
                    "employee_id": p.employee_id,
                    "employee_name": p.employee.full_name,
                    "department": p.employee.department.name,
                    "category": "Incomplete Mandatory Training",
                    "severity": "high",
                    "owner_type": "employee",
                    "summary": "Mandatory POSH compliance training not yet completed.",
                    "evidence": [f"{posh_pending[0].title} — status: {posh_pending[0].status.value}, due: {posh_pending[0].due_date}"],
                }
            )

    # Check repeated low scores across submitted feedback
    low_feedback = db.scalars(
        select(FeedbackSurvey).where(FeedbackSurvey.satisfaction_score <= 2)
    ).all()
    if len(low_feedback) >= 2:
        alerts.append(
            {
                "employee_id": None,
                "employee_name": "Organisation Cohort",
                "department": "All Departments",
                "category": "Repeated Employee Concerns",
                "severity": "high",
                "owner_type": "hr",
                "summary": f"{len(low_feedback)} confidential survey/feedback submission(s) rated 2 or lower.",
                "evidence": ["Aggregated anonymously from feedback_surveys (individual author identity protected)."],
            }
        )

    return {
        "methodology": "Transparent rule-based health checks calculated live from SQLite tasks, milestones, buddy links, feedback flags, and anonymous survey thresholds.",
        "total_alerts": len(alerts),
        "high_severity_count": sum(1 for a in alerts if a["severity"] == "high"),
        "alerts": alerts,
    }


def get_hr_feedback_summary(db: Session) -> dict:
    records = db.scalars(select(FeedbackSurvey).order_by(FeedbackSurvey.submitted_at.desc())).all()
    users = {u.id: u for u in db.scalars(select(User)).all()}

    total = len(records)
    avg_sat = round(sum(r.satisfaction_score for r in records) / total, 2) if total else None
    avg_clarity = round(sum(r.clarity_score for r in records) / total, 2) if total else None

    by_category: dict[str, list[FeedbackSurvey]] = defaultdict(list)
    by_dept: dict[str, list[FeedbackSurvey]] = defaultdict(list)
    dept_unique_employees: dict[str, set[int]] = defaultdict(set)
    for r in records:
        by_category[r.feedback_type].append(r)
        u = users.get(r.employee_id)
        if u and u.department:
            by_dept[u.department.name].append(r)
            dept_unique_employees[u.department.name].add(r.employee_id)

    # Also check total cohort size per department to prevent re-identification
    min_cohort = 2
    dept_headcount: dict[str, int] = defaultdict(int)
    for p in _active_profiles(db):
        if p.employee and p.employee.department:
            dept_headcount[p.employee.department.name] += 1

    categories = [
        {
            "category": cat,
            "responses": len(items),
            "avg_satisfaction": round(sum(x.satisfaction_score for x in items) / len(items), 2),
            "avg_clarity": round(sum(x.clarity_score for x in items) / len(items), 2),
        }
        for cat, items in sorted(by_category.items())
    ]

    departments = []
    for dept, items in sorted(by_dept.items()):
        suppressed = dept_headcount.get(dept, 0) < min_cohort or len(dept_unique_employees[dept]) < min_cohort
        departments.append(
            {
                "department": dept,
                "responses": len(items),
                "avg_satisfaction": None if suppressed else round(sum(x.satisfaction_score for x in items) / len(items), 2),
                "avg_clarity": None if suppressed else round(sum(x.clarity_score for x in items) / len(items), 2),
                "suppressed_small_cohort": suppressed,
            }
        )

    # Respect confidentiality: mask employee identity AND small-cohort departments
    recent_anonymous = []
    for r in records[:10]:
        dept_name = users[r.employee_id].department.name if r.employee_id in users and users[r.employee_id].department else "Unknown"
        suppressed = (
            dept_headcount.get(dept_name, 0) < min_cohort
            or len(dept_unique_employees[dept_name]) < min_cohort
        )
        recent_anonymous.append(
            {
                "id": r.id,
                "category": r.feedback_type,
                "department": "Suppressed (small cohort)" if suppressed else dept_name,
                "satisfaction_score": r.satisfaction_score,
                "clarity_score": r.clarity_score,
                "comment": None if suppressed else r.comment,
                "submitted_at": r.submitted_at,
                "suppressed_small_cohort": suppressed,
            }
        )

    return {
        "confidentiality_note": "Employee identities are masked and departments with fewer than 2 joiners are suppressed in HR feedback summaries to prevent re-identification.",
        "total_responses": total,
        "avg_satisfaction": avg_sat,
        "avg_clarity": avg_clarity,
        "by_category": categories,
        "by_department": departments,
        "recent_anonymous": recent_anonymous,
    }


def get_hr_interventions(db: Session, status_filter: str | None = None) -> list[dict]:
    profiles = db.scalars(select(OnboardingProfile)).all()
    profile_map = {p.id: p for p in profiles}
    user_map = emp_svc._load_user_names(db)
    query = select(Intervention).order_by(Intervention.created_at.desc())
    items = db.scalars(query).all()
    if status_filter and status_filter != "all":
        items = [i for i in items if i.status.value == status_filter]
    return [serialize_intervention(i, user_map, profile_map) for i in items]


def get_hr_overview(db: Session) -> dict:
    directory = get_hr_directory(db)
    analytics = get_hr_analytics(db)
    health = get_hr_health_indicators(db)
    interventions = get_hr_interventions(db)
    feedback = get_hr_feedback_summary(db)

    avg_completion = (
        round(sum(r["progress_percent"] for r in directory) / len(directory))
        if directory else 0
    )
    pending_activities = sum(r["pending_tasks_count"] for r in directory)
    overdue_activities = sum(r["overdue_tasks_count"] for r in directory)
    attention_employees = [
        r for r in directory
        if r["health_status"] != "on_track" or r["overdue_tasks_count"] > 0 or r["manager_feedback_pending"]
    ]
    upcoming_milestones = [
        {**r["next_milestone"], "employee_name": r["full_name"], "department": r["department"], "employee_id": r["employee_id"]}
        for r in directory
        if r["next_milestone"]
    ]
    upcoming_milestones.sort(key=lambda m: m.get("due_date") or date.max)

    return {
        "stats": {
            "total_joiners": len(directory),
            "overall_completion": avg_completion,
            "pending_activities": pending_activities,
            "overdue_activities": overdue_activities,
            "employees_needing_attention": len(attention_employees),
            "high_severity_alerts": health["high_severity_count"],
            "awaiting_interventions": sum(1 for i in interventions if i["status"] == InterventionStatus.AWAITING_APPROVAL.value),
            "survey_responses": feedback["total_responses"],
        },
        "directory": directory,
        "analytics": analytics,
        "health_preview": health["alerts"][:5],
        "upcoming_milestones": upcoming_milestones[:5],
        "interventions_preview": interventions[:5],
    }


def get_hr_employee_journey(db: Session, employee_id: int) -> dict:
    profile = emp_svc.get_employee_profile(db, employee_id)
    return {
        "profile": emp_svc.serialize_profile(profile),
        "phases": emp_svc.get_phases_payload(db, profile),
        "milestones": emp_svc.get_milestones_for_profile(db, profile),
        "development": emp_svc.get_development_payload(db, profile),
    }
