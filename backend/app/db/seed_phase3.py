"""Idempotent Phase 3 seed script for AV Elevate (by AceVector).

Preserves all Phase 1 and Phase 2 records and seeds initial rule-based
SmartNudge and Intervention rows derived directly from the 5 employee scenarios.
No historical trend points are fabricated.

Run with:
    python -m app.db.seed_phase3
"""

from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.db.migrations import ensure_additive_columns
from app.db.seed_phase2 import seed_phase2
from app.models import (
    Intervention,
    InterventionStatus,
    NudgeSeverity,
    NudgeStatus,
    OnboardingProfile,
    OnboardingTask,
    OwnerType,
    SmartNudge,
    User,
)


def seed_phase3() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_additive_columns(engine)
    seed_phase2()

    db = SessionLocal()
    try:
        profiles = {
            p.employee.full_name: p for p in db.scalars(select(OnboardingProfile)).all()
        }
        ananya = db.scalar(select(User).where(User.email == "ananya.sharma@elevate.local"))

        def _find_task(profile: OnboardingProfile, keyword: str) -> OnboardingTask | None:
            return db.scalar(
                select(OnboardingTask).where(
                    OnboardingTask.profile_id == profile.id,
                    OnboardingTask.title.ilike(f"%{keyword}%"),
                )
            )

        nudge_specs = [
            {
                "employee": "Aarav Mehta",
                "task_kw": "Manager feedback",
                "friction_type": "missing_manager_feedback",
                "title": "Manager feedback pending after technical training",
                "message": "Aarav Mehta has completed technical training, but manager feedback and role alignment discussion are still pending. Action sits with the reporting manager, not the employee.",
                "owner_type": OwnerType.MANAGER,
                "owner_user": lambda p: p.manager_id,
                "severity": NudgeSeverity.HIGH,
            },
            {
                "employee": "Priya Nair",
                "task_kw": "Role shadowing",
                "friction_type": "shadowing_in_progress",
                "title": "Role shadowing and job-specific learning in progress",
                "message": "Priya Nair is actively progressing through product engineering training and role shadowing. Schedule a brief check-in to remove cross-functional questions.",
                "owner_type": OwnerType.EMPLOYEE,
                "owner_user": lambda p: p.employee_id,
                "severity": NudgeSeverity.LOW,
            },
            {
                "employee": "Rohan Gupta",
                "task_kw": "90-day milestone review",
                "friction_type": "upcoming_milestone_review",
                "title": "90-day milestone review approaching",
                "message": "Rohan Gupta is at 90% completion with the formal 90-day milestone review approaching. Prepare review calibration notes and goal sign-off.",
                "owner_type": OwnerType.MANAGER,
                "owner_user": lambda p: p.manager_id,
                "severity": NudgeSeverity.MEDIUM,
            },
            {
                "employee": "Sneha Iyer",
                "task_kw": "POSH training",
                "friction_type": "incomplete_mandatory_training",
                "title": "Mandatory POSH training and orientation pending",
                "message": "Sneha Iyer has not yet completed mandatory POSH awareness training and business orientation within the Day 1–30 window.",
                "owner_type": OwnerType.EMPLOYEE,
                "owner_user": lambda p: p.employee_id,
                "severity": NudgeSeverity.HIGH,
            },
            {
                "employee": "Kabir Malhotra",
                "task_kw": "business",
                "friction_type": "pending_business_overview",
                "title": "Functional business overview pending",
                "message": "Kabir Malhotra completed customer and product training certification; functional business overview remains pending to finish Day 1–30 orientation.",
                "owner_type": OwnerType.EMPLOYEE,
                "owner_user": lambda p: p.employee_id,
                "severity": NudgeSeverity.MEDIUM,
            },
        ]

        nudges_by_emp: dict[str, SmartNudge] = {}
        for spec in nudge_specs:
            profile = profiles.get(spec["employee"])
            if not profile:
                continue
            existing = db.scalar(
                select(SmartNudge).where(
                    SmartNudge.profile_id == profile.id,
                    SmartNudge.friction_type == spec["friction_type"],
                )
            )
            if existing:
                nudges_by_emp[spec["employee"]] = existing
                continue
            task = _find_task(profile, spec["task_kw"])
            nudge = SmartNudge(
                profile_id=profile.id,
                task_id=task.id if task else None,
                friction_type=spec["friction_type"],
                title=spec["title"],
                message=spec["message"],
                owner_type=spec["owner_type"],
                responsible_owner_id=spec["owner_user"](profile),
                severity=spec["severity"],
                status=NudgeStatus.OPEN,
            )
            db.add(nudge)
            db.flush()
            nudges_by_emp[spec["employee"]] = nudge

        intervention_specs = [
            {
                "employee": "Aarav Mehta",
                "problem_summary": "Pending manager feedback blocking Day 30–90 calibration",
                "context_investigation": "Rule-based check detected technical training completed (15/20 tasks done) while 'Manager feedback on technical training & role alignment' remains pending under Rahul Verma.",
                "owner_type": OwnerType.MANAGER,
                "owner_user_id": lambda p: p.manager_id,
                "recommended_action": "Schedule a 30-minute technical feedback and role alignment 1:1 with Aarav Mehta and mark the manager-owned task complete once done.",
            },
            {
                "employee": "Sneha Iyer",
                "problem_summary": "Incomplete mandatory POSH training & business orientation",
                "context_investigation": "Rule-based compliance check found mandatory POSH training and Day 1–30 business orientation are still NOT STARTED at Day 19 (35% overall progress).",
                "owner_type": OwnerType.HR,
                "owner_user_id": lambda p: ananya.id if ananya else p.manager_id,
                "recommended_action": "Send a supportive personalised reminder highlighting the POSH deadline and offer a 15-minute orientation slot during People Ops office hours.",
            },
            {
                "employee": "Rohan Gupta",
                "problem_summary": "Upcoming 90-day milestone review preparation",
                "context_investigation": "Rohan Gupta has completed 18/20 tasks (90% progress) with Day 90 approaching. Formal milestone review sign-off is currently in progress.",
                "owner_type": OwnerType.MANAGER,
                "owner_user_id": lambda p: p.manager_id,
                "recommended_action": "Confirm 90-day review calendar invite with Ananya Sharma and share stakeholder feedback summary prior to the session.",
            },
        ]

        for spec in intervention_specs:
            profile = profiles.get(spec["employee"])
            if not profile:
                continue
            existing = db.scalar(
                select(Intervention).where(
                    Intervention.profile_id == profile.id,
                    Intervention.problem_summary == spec["problem_summary"],
                )
            )
            if existing:
                continue
            nudge = nudges_by_emp.get(spec["employee"])
            db.add(
                Intervention(
                    profile_id=profile.id,
                    nudge_id=nudge.id if nudge else None,
                    problem_summary=spec["problem_summary"],
                    context_investigation=spec["context_investigation"],
                    owner_type=spec["owner_type"],
                    owner_user_id=spec["owner_user_id"](profile),
                    recommended_action=spec["recommended_action"],
                    requires_approval=True,
                    status=InterventionStatus.AWAITING_APPROVAL,
                )
            )

        db.commit()
        print("AV Elevate Phase 3 seed completed successfully (rule-based nudges & interventions).")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_phase3()
