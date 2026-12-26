"""Deterministic, explainable Smart Nudges & Friction Detection Engine (Phase 6).

Key design guarantees:
- Every alert cites concrete SQLite database evidence (never fabricated).
- Intelligent owner attribution routes reminders to the TRUE responsible owner
  (e.g., Aarav's pending manager feedback notifies Rahul Verma, not Aarav).
- Deduplication via `dedupe_key` prevents duplicate active nudges.
- Re-evaluation automatically resolves nudges when their trigger clears.
- Full immutable audit trail stored in `nudge_audit_logs`.
- Lightweight `evaluate_profile_nudges(db, profile_id)` avoids full-DB scans
  after single-record workflow edits.
"""

import json
import logging
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    FeedbackSurvey,
    HealthIndicator,
    NudgeAuditLog,
    NudgeSeverity,
    NudgeStatus,
    OnboardingProfile,
    OnboardingTask,
    OwnerType,
    ShadowingSession,
    SmartNudge,
    TaskStatus,
    User,
    UserRole,
)
from app.models.onboarding import Milestone

logger = logging.getLogger("avelevate.nudges")

ACTIVE_STATUSES = {
    NudgeStatus.DETECTED,
    NudgeStatus.ACTIVE,
    NudgeStatus.OPEN,
    NudgeStatus.ACKNOWLEDGED,
    NudgeStatus.IN_PROGRESS,
    NudgeStatus.ESCALATED,
}

ALLOWED_TRANSITIONS: dict[NudgeStatus, set[NudgeStatus]] = {
    NudgeStatus.DETECTED: {NudgeStatus.ACTIVE, NudgeStatus.ACKNOWLEDGED, NudgeStatus.RESOLVED, NudgeStatus.DISMISSED},
    NudgeStatus.OPEN: {NudgeStatus.ACKNOWLEDGED, NudgeStatus.IN_PROGRESS, NudgeStatus.ESCALATED, NudgeStatus.RESOLVED, NudgeStatus.DISMISSED},
    NudgeStatus.ACTIVE: {NudgeStatus.ACKNOWLEDGED, NudgeStatus.IN_PROGRESS, NudgeStatus.ESCALATED, NudgeStatus.RESOLVED, NudgeStatus.DISMISSED},
    NudgeStatus.ACKNOWLEDGED: {NudgeStatus.IN_PROGRESS, NudgeStatus.ESCALATED, NudgeStatus.RESOLVED, NudgeStatus.DISMISSED},
    NudgeStatus.IN_PROGRESS: {NudgeStatus.ESCALATED, NudgeStatus.RESOLVED, NudgeStatus.DISMISSED},
    NudgeStatus.ESCALATED: {NudgeStatus.ACKNOWLEDGED, NudgeStatus.IN_PROGRESS, NudgeStatus.RESOLVED, NudgeStatus.DISMISSED},
    NudgeStatus.RESOLVED: set(),
    NudgeStatus.DISMISSED: set(),
}

# Transparent rule catalogue exposed via GET /api/v1/nudges/rules
RULE_CATALOGUE: list[dict[str, str]] = [
    {"rule_id": "TASK_OVERDUE", "category": "Task Risk", "description": "Incomplete onboarding task past its target deadline.", "trigger_condition": "status != completed and due_date < today", "severity": "high / critical", "owner_resolution": "Attributed to the task's actual owner (employee, manager, or HR).", "resolution_condition": "Task marked COMPLETED."},
    {"rule_id": "TASK_APPROACHING_DEADLINE", "category": "Task Risk", "description": "Incomplete task due within the next 7 days.", "trigger_condition": "status != completed and 0 <= due_date - today <= 7 days", "severity": "medium", "owner_resolution": "Task owner.", "resolution_condition": "Task completed or deadline moved."},
    {"rule_id": "TASK_DEPENDENCY_BLOCKED", "category": "Task Risk", "description": "Pending task waiting on an incomplete prerequisite task.", "trigger_condition": "depends_on_task.status != completed", "severity": "medium", "owner_resolution": "Owner of the blocking prerequisite task.", "resolution_condition": "Prerequisite task completed."},
    {"rule_id": "TASK_STALLED_IN_PROGRESS", "category": "Task Risk", "description": "Task marked IN PROGRESS past its target deadline.", "trigger_condition": "status == in_progress and due_date < today", "severity": "high", "owner_resolution": "Task owner.", "resolution_condition": "Task completed."},
    {"rule_id": "MANDATORY_ACTIVITY_INCOMPLETE", "category": "Task Risk", "description": "Mandatory Day 1–30 activity still NOT STARTED past Day 10.", "trigger_condition": "is_mandatory and status == pending and days_elapsed >= 10", "severity": "high", "owner_resolution": "Task owner.", "resolution_condition": "Task started or completed."},
    {"rule_id": "MILESTONE_MISSED", "category": "Milestone Risk", "description": "Onboarding milestone checkpoint past due date.", "trigger_condition": "milestone.status != completed and due_date < today", "severity": "high", "owner_resolution": "Reporting manager.", "resolution_condition": "Milestone completed."},
    {"rule_id": "MILESTONE_DAY30_UPCOMING", "category": "Milestone Risk", "description": "Day 30 review checkpoint due within 14 days.", "trigger_condition": "target_day == 30 and incomplete and 0 <= due - today <= 14", "severity": "medium", "owner_resolution": "Reporting manager.", "resolution_condition": "Milestone completed."},
    {"rule_id": "MILESTONE_DAY60_UPCOMING", "category": "Milestone Risk", "description": "Day 60 check-in milestone due within 14 days.", "trigger_condition": "target_day == 60 and incomplete and 0 <= due - today <= 14", "severity": "medium", "owner_resolution": "Reporting manager.", "resolution_condition": "Milestone completed."},
    {"rule_id": "MILESTONE_DAY90_UPCOMING", "category": "Milestone Risk", "description": "90-day milestone review approaching within 14 days.", "trigger_condition": "target_day == 90 and incomplete and 0 <= due - today <= 14", "severity": "medium", "owner_resolution": "Reporting manager.", "resolution_condition": "Milestone completed."},
    {"rule_id": "MISSING_MANAGER_FEEDBACK", "category": "Experience Risk", "description": "Employee completed initial training but manager feedback is pending.", "trigger_condition": "profile.manager_feedback_pending == True", "severity": "high", "owner_resolution": "Reporting manager (never unnecessarily nudges the employee).", "resolution_condition": "Manager marks feedback task COMPLETED."},
    {"rule_id": "MISSING_BUDDY_ASSIGNMENT", "category": "Experience Risk", "description": "New joiner has no onboarding buddy assigned.", "trigger_condition": "profile.buddy_id is None", "severity": "high", "owner_resolution": "Reporting manager.", "resolution_condition": "Buddy assigned to employee profile."},
    {"rule_id": "MANDATORY_TRAINING_PENDING", "category": "Experience Risk", "description": "Mandatory POSH or workplace compliance training incomplete.", "trigger_condition": "POSH task status != completed", "severity": "high / critical", "owner_resolution": "Employee (plus escalated HR visibility when overdue).", "resolution_condition": "POSH training task COMPLETED."},
    {"rule_id": "MISSING_ROLE_SHADOWING", "category": "Experience Risk", "description": "No completed or in-progress shadowing session by Day 15+.", "trigger_condition": "days_elapsed >= 15 and no shadowing session started/completed", "severity": "medium", "owner_resolution": "Reporting manager.", "resolution_condition": "At least one shadowing session started or completed."},
    {"rule_id": "INCOMPLETE_SURVEY", "category": "Experience Risk", "description": "30-day or 90-day confidential experience survey overdue.", "trigger_condition": "days_elapsed >= 30 without survey_30 OR >= 80 without survey_90", "severity": "medium", "owner_resolution": "Employee.", "resolution_condition": "Survey submitted."},
    {"rule_id": "REPEATED_LOW_FEEDBACK", "category": "Experience Risk", "description": "Two or more confidential feedback submissions rated <= 2/5.", "trigger_condition": "count(satisfaction_score <= 2) >= 2", "severity": "high", "owner_resolution": "HR Operations (anonymised; author identity protected).", "resolution_condition": "HR reviews and resolves intervention."},
    {"rule_id": "PROGRESS_GAP", "category": "Progress Risk", "description": "Actual onboarding completion lags expected Day/90 pace by >= 20%.", "trigger_condition": "expected_pct - actual_pct >= 20", "severity": "high", "owner_resolution": "Reporting manager.", "resolution_condition": "Progress gap drops below 20%."},
    {"rule_id": "MULTIPLE_UNRESOLVED_BLOCKERS", "category": "Progress Risk", "description": "Three or more high/critical unresolved blockers affecting one joiner.", "trigger_condition": "count(high/critical signals for profile) >= 3", "severity": "critical", "owner_resolution": "Reporting manager (auto-escalated to HR visibility).", "resolution_condition": "Fewer than 3 high/critical blockers remain."},
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _log_audit(
    db: Session,
    *,
    nudge_id: int,
    from_status: str | None,
    to_status: str,
    actor_user_id: int | None = None,
    actor_role: str = "system",
    note: str | None = None,
    evidence: list[str] | None = None,
) -> None:
    db.add(
        NudgeAuditLog(
            nudge_id=nudge_id,
            from_status=from_status,
            to_status=to_status,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            note=note,
            evidence_snapshot_json=json.dumps(evidence) if evidence is not None else None,
        )
    )


def _resolve_owner_user(
    profile: OnboardingProfile,
    owner_type: OwnerType,
    hr_lead_id: int | None,
) -> int | None:
    if owner_type == OwnerType.EMPLOYEE:
        return profile.employee_id
    if owner_type == OwnerType.MANAGER:
        return profile.manager_id
    return hr_lead_id or profile.manager_id


def _build_signals_for_profile(
    db: Session,
    profile: OnboardingProfile,
    hr_lead_id: int | None,
    user_map: dict[int, str],
) -> list[dict[str, Any]]:
    today = date.today()
    emp = profile.employee
    days_elapsed = max(0, (today - profile.start_date).days)
    tasks = db.scalars(
        select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)
    ).all()
    task_map = {t.id: t for t in tasks}
    milestones = db.scalars(
        select(Milestone).where(Milestone.profile_id == profile.id)
    ).all()
    shadowing = db.scalars(
        select(ShadowingSession).where(ShadowingSession.profile_id == profile.id)
    ).all()
    surveys = db.scalars(
        select(FeedbackSurvey).where(
            FeedbackSurvey.employee_id == profile.employee_id,
            FeedbackSurvey.survey_stage.in_(["survey_30", "survey_90"]),
        )
    ).all()
    completed_surveys = {s.survey_stage for s in surveys}

    signals: list[dict[str, Any]] = []

    def add_signal(
        *,
        rule_id: str,
        friction_type: str,
        title: str,
        message: str,
        severity: NudgeSeverity,
        owner_type: OwnerType,
        recommended_action: str,
        evidence: list[str],
        task_id: int | None = None,
        dedupe_suffix: str = "",
    ) -> None:
        key = f"p{profile.id}:{rule_id}:{dedupe_suffix or (task_id or 'profile')}"
        signals.append(
            {
                "profile_id": profile.id,
                "task_id": task_id,
                "rule_id": rule_id,
                "dedupe_key": key,
                "friction_type": friction_type,
                "title": title,
                "message": message,
                "severity": severity,
                "owner_type": owner_type,
                "responsible_owner_id": _resolve_owner_user(profile, owner_type, hr_lead_id),
                "recommended_action": recommended_action,
                "evidence": evidence,
            }
        )

    # A. TASK RISKS
    for task in tasks:
        if task.status == TaskStatus.COMPLETED:
            continue

        is_posh = "POSH" in task.title.upper()
        days_until = (task.due_date - today).days if task.due_date else None
        owner_name = user_map.get(task.responsible_user_id) if task.responsible_user_id else task.owner_type.value

        if is_posh:
            sev = NudgeSeverity.CRITICAL if (days_until is not None and days_until < 0) else NudgeSeverity.HIGH
            add_signal(
                rule_id="MANDATORY_TRAINING_PENDING",
                friction_type="incomplete_mandatory_training",
                title=f"Mandatory POSH training pending for {emp.full_name}",
                message=f"Mandatory compliance module '{task.title}' is {task.status.value.replace('_', ' ').upper()}."
                + (f" Overdue by {abs(days_until)} day(s)." if (days_until is not None and days_until < 0) else f" Due {task.due_date}."),
                severity=sev,
                owner_type=OwnerType.EMPLOYEE,
                recommended_action=f"Complete '{task.title}' in the Learning Centre and pass the knowledge check.",
                evidence=[
                    f"Task: {task.title}",
                    f"Status: {task.status.value}",
                    f"Due date: {task.due_date}",
                    f"Days elapsed: {days_elapsed}",
                ],
                task_id=task.id,
            )
            continue

        if days_until is not None and days_until < 0:
            days_late = abs(days_until)
            rule = "TASK_STALLED_IN_PROGRESS" if task.status == TaskStatus.IN_PROGRESS else "TASK_OVERDUE"
            sev = NudgeSeverity.CRITICAL if days_late >= 14 else NudgeSeverity.HIGH
            add_signal(
                rule_id=rule,
                friction_type="stalled_task" if rule == "TASK_STALLED_IN_PROGRESS" else "overdue_task",
                title=f"Overdue: {task.title}",
                message=f"'{task.title}' is {days_late} day(s) past its deadline ({task.due_date}). Responsible owner: {owner_name}.",
                severity=sev,
                owner_type=task.owner_type,
                recommended_action=f"Follow up with {owner_name} ({task.owner_type.value}) to complete or reschedule '{task.title}'.",
                evidence=[
                    f"Task ID: {task.id}",
                    f"Status: {task.status.value}",
                    f"Due date: {task.due_date} ({days_late} days overdue)",
                    f"Task owner: {task.owner_type.value} ({owner_name})",
                ],
                task_id=task.id,
            )
        elif days_until is not None and 0 <= days_until <= 7:
            add_signal(
                rule_id="TASK_APPROACHING_DEADLINE",
                friction_type="approaching_deadline",
                title=f"Upcoming deadline: {task.title}",
                message=f"'{task.title}' is due in {days_until} day(s) ({task.due_date}).",
                severity=NudgeSeverity.MEDIUM,
                owner_type=task.owner_type,
                recommended_action=f"Allocate time before {task.due_date} to finish '{task.title}'.",
                evidence=[
                    f"Due date: {task.due_date} (in {days_until} days)",
                    f"Status: {task.status.value}",
                    f"Owner: {task.owner_type.value}",
                ],
                task_id=task.id,
            )

        if task.depends_on_task_id and task.depends_on_task_id in task_map:
            dep = task_map[task.depends_on_task_id]
            # Only flag active dependency blocks that are overdue or due within 14 days (prevents alert fatigue)
            if dep.status != TaskStatus.COMPLETED and (days_until is None or days_until <= 14):
                add_signal(
                    rule_id="TASK_DEPENDENCY_BLOCKED",
                    friction_type="dependency_blocked",
                    title=f"Blocked by dependency: {task.title}",
                    message=f"'{task.title}' cannot proceed smoothly until prerequisite '{dep.title}' ({dep.owner_type.value}) is completed.",
                    severity=NudgeSeverity.MEDIUM,
                    owner_type=dep.owner_type,
                    recommended_action=f"Complete prerequisite '{dep.title}' to unblock '{task.title}'.",
                    evidence=[
                        f"Blocked task: {task.title}",
                        f"Prerequisite: {dep.title} (status: {dep.status.value}, owner: {dep.owner_type.value})",
                    ],
                    task_id=task.id,
                )

    # B. MILESTONE RISKS
    for ms in milestones:
        if ms.status == TaskStatus.COMPLETED or not ms.due_date:
            continue
        days_until = (ms.due_date - today).days
        if days_until < 0:
            add_signal(
                rule_id="MILESTONE_MISSED",
                friction_type="missed_milestone",
                title=f"Missed milestone: {ms.title}",
                message=f"{emp.full_name}'s Day {ms.target_day} milestone '{ms.title}' is {abs(days_until)} day(s) overdue.",
                severity=NudgeSeverity.HIGH,
                owner_type=OwnerType.MANAGER,
                recommended_action=f"Schedule and complete the '{ms.title}' checkpoint with {emp.full_name}.",
                evidence=[
                    f"Milestone: {ms.title} (target Day {ms.target_day})",
                    f"Due date: {ms.due_date} ({abs(days_until)} days overdue)",
                ],
                dedupe_suffix=f"ms-{ms.id}",
            )
        elif 0 <= days_until <= 14 and ms.target_day in (30, 60, 90):
            add_signal(
                rule_id=f"MILESTONE_DAY{ms.target_day}_UPCOMING",
                friction_type="upcoming_milestone_review",
                title=f"Day {ms.target_day} milestone approaching: {ms.title}",
                message=f"{emp.full_name}'s Day {ms.target_day} checkpoint is due in {days_until} day(s) ({ms.due_date}).",
                severity=NudgeSeverity.MEDIUM,
                owner_type=OwnerType.MANAGER,
                recommended_action=f"Prepare calibration notes and confirm calendar invite for {emp.full_name}'s Day {ms.target_day} review.",
                evidence=[
                    f"Milestone: {ms.title} (target Day {ms.target_day})",
                    f"Due date: {ms.due_date} (in {days_until} days)",
                    f"Current progress: {profile.progress_percent}%",
                ],
                dedupe_suffix=f"ms-{ms.id}",
            )

    # C. ONBOARDING EXPERIENCE RISKS
    if profile.manager_feedback_pending:
        mgr_name = profile.manager.full_name if profile.manager else "Assigned Manager"
        add_signal(
            rule_id="MISSING_MANAGER_FEEDBACK",
            friction_type="missing_manager_feedback",
            title=f"Manager feedback pending for {emp.full_name}",
            message=f"{emp.full_name} completed initial training, but feedback from {mgr_name} is still pending. Reminder is routed to the manager, not the employee.",
            severity=NudgeSeverity.HIGH,
            owner_type=OwnerType.MANAGER,
            recommended_action=f"Hold a short feedback & role-alignment 1:1 with {emp.full_name} and mark the manager-owned feedback task COMPLETED.",
            evidence=[
                f"Employee progress: {profile.progress_percent}%",
                f"onboarding_profiles.manager_feedback_pending = True",
                f"Responsible manager: {mgr_name}",
            ],
            dedupe_suffix="feedback",
        )

    if profile.buddy_id is None:
        add_signal(
            rule_id="MISSING_BUDDY_ASSIGNMENT",
            friction_type="missing_buddy",
            title=f"No onboarding buddy assigned to {emp.full_name}",
            message=f"{emp.full_name} does not yet have an assigned onboarding buddy to help with daily questions.",
            severity=NudgeSeverity.HIGH,
            owner_type=OwnerType.MANAGER,
            recommended_action=f"Assign a peer buddy to {emp.full_name} in Manager Team Management.",
            evidence=["onboarding_profiles.buddy_id is NULL"],
            dedupe_suffix="buddy",
        )

    if days_elapsed >= 15 and not any(s.status in (TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED) for s in shadowing):
        add_signal(
            rule_id="MISSING_ROLE_SHADOWING",
            friction_type="missing_shadowing",
            title=f"Role shadowing not started for {emp.full_name}",
            message=f"At Day {days_elapsed}, no role-shadowing sessions are in progress or completed yet.",
            severity=NudgeSeverity.MEDIUM,
            owner_type=OwnerType.MANAGER,
            recommended_action=f"Coordinate at least one practical role-shadowing session for {emp.full_name}.",
            evidence=[f"Days elapsed: {days_elapsed}", f"Shadowing sessions logged: {len(shadowing)}"],
            dedupe_suffix="shadowing",
        )

    if days_elapsed >= 30 and "survey_30" not in completed_surveys:
        add_signal(
            rule_id="INCOMPLETE_SURVEY",
            friction_type="incomplete_survey",
            title="30-day experience survey pending",
            message=f"It is Day {days_elapsed} of onboarding; please complete your confidential 30-day experience survey.",
            severity=NudgeSeverity.MEDIUM,
            owner_type=OwnerType.EMPLOYEE,
            recommended_action="Open Feedback & Surveys and submit your 30-day experience survey.",
            evidence=[f"Days elapsed: {days_elapsed}", "survey_30 submission not found"],
            dedupe_suffix="survey_30",
        )
    if days_elapsed >= 80 and "survey_90" not in completed_surveys:
        add_signal(
            rule_id="INCOMPLETE_SURVEY",
            friction_type="incomplete_survey",
            title="90-day experience survey approaching",
            message=f"At Day {days_elapsed}, your confidential 90-day onboarding survey is ready to submit.",
            severity=NudgeSeverity.MEDIUM,
            owner_type=OwnerType.EMPLOYEE,
            recommended_action="Open Feedback & Surveys and complete your 90-day survey.",
            evidence=[f"Days elapsed: {days_elapsed}", "survey_90 submission not found"],
            dedupe_suffix="survey_90",
        )

    # D. PROGRESS RISKS
    expected_pct = min(100, round((days_elapsed / 90) * 100))
    gap = expected_pct - profile.progress_percent
    if gap >= 20:
        add_signal(
            rule_id="PROGRESS_GAP",
            friction_type="progress_gap",
            title=f"Onboarding pace lag ({gap}% behind schedule)",
            message=f"{emp.full_name} is at {profile.progress_percent}% completion vs ~{expected_pct}% expected at Day {days_elapsed}.",
            severity=NudgeSeverity.HIGH,
            owner_type=OwnerType.MANAGER,
            recommended_action=f"Review pending blockers with {emp.full_name} and reprioritise overdue milestones.",
            evidence=[
                f"Days elapsed: {days_elapsed} / 90",
                f"Expected pace: ~{expected_pct}%",
                f"Actual progress: {profile.progress_percent}% (gap: {gap}%)",
            ],
            dedupe_suffix="gap",
        )

    high_crit_count = sum(1 for s in signals if s["severity"] in (NudgeSeverity.HIGH, NudgeSeverity.CRITICAL))
    if high_crit_count >= 3:
        add_signal(
            rule_id="MULTIPLE_UNRESOLVED_BLOCKERS",
            friction_type="multiple_blockers",
            title=f"Multiple unresolved blockers ({high_crit_count}) for {emp.full_name}",
            message=f"{emp.full_name} has {high_crit_count} concurrent high/critical onboarding risks requiring coordinated intervention.",
            severity=NudgeSeverity.CRITICAL,
            owner_type=OwnerType.MANAGER,
            recommended_action="Conduct a focused unblock review with HR and the reporting manager.",
            evidence=[f"Concurrent high/critical signals detected: {high_crit_count}"],
            dedupe_suffix="multi",
        )

    return signals


def _apply_signals(
    db: Session,
    signals: list[dict[str, Any]],
    scoped_profile_ids: list[int],
    actor_user_id: int | None = None,
    trigger: str = "evaluation",
) -> dict[str, int]:
    now = _utcnow()
    existing_all = db.scalars(
        select(SmartNudge).where(SmartNudge.profile_id.in_(scoped_profile_ids))
    ).all() if scoped_profile_ids else []

    active_by_key: dict[str, SmartNudge] = {}
    for n in existing_all:
        if n.status in ACTIVE_STATUSES and n.dedupe_key:
            active_by_key[n.dedupe_key] = n

    seen_keys: set[str] = set()
    created = 0
    updated = 0
    escalated = 0
    auto_resolved = 0

    for sig in signals:
        key = sig["dedupe_key"]
        seen_keys.add(key)
        existing = active_by_key.get(key)

        # Fallback dedupe for legacy Phase 3 seeded nudges missing dedupe_key
        if not existing:
            existing = next(
                (
                    n for n in existing_all
                    if n.status in ACTIVE_STATUSES
                    and n.profile_id == sig["profile_id"]
                    and n.friction_type == sig["friction_type"]
                    and (n.dedupe_key is None or n.dedupe_key == key)
                ),
                None,
            )

        ev_json = json.dumps(sig["evidence"])
        if not existing:
            nudge = SmartNudge(
                profile_id=sig["profile_id"],
                task_id=sig["task_id"],
                rule_id=sig["rule_id"],
                dedupe_key=key,
                friction_type=sig["friction_type"],
                title=sig["title"],
                message=sig["message"],
                evidence_json=ev_json,
                recommended_action=sig["recommended_action"],
                owner_type=sig["owner_type"],
                responsible_owner_id=sig["responsible_owner_id"],
                severity=sig["severity"],
                status=NudgeStatus.ESCALATED if sig["severity"] == NudgeSeverity.CRITICAL else NudgeStatus.ACTIVE,
                escalated_at=now if sig["severity"] == NudgeSeverity.CRITICAL else None,
                escalation_reason="Auto-escalated due to CRITICAL severity rule trigger." if sig["severity"] == NudgeSeverity.CRITICAL else None,
                last_evaluated_at=now,
            )
            db.add(nudge)
            db.flush()
            _log_audit(
                db,
                nudge_id=nudge.id,
                from_status=NudgeStatus.DETECTED.value,
                to_status=nudge.status.value,
                actor_user_id=actor_user_id,
                actor_role="system",
                note=f"Rule {sig['rule_id']} triggered ({trigger}).",
                evidence=sig["evidence"],
            )
            created += 1
            if nudge.status == NudgeStatus.ESCALATED:
                escalated += 1
        else:
            existing.rule_id = sig["rule_id"]
            existing.dedupe_key = key
            existing.title = sig["title"]
            existing.message = sig["message"]
            existing.evidence_json = ev_json
            existing.recommended_action = sig["recommended_action"]
            existing.owner_type = sig["owner_type"]
            existing.responsible_owner_id = sig["responsible_owner_id"]
            existing.severity = sig["severity"]
            existing.last_evaluated_at = now
            updated += 1

            # Auto-escalate if severity became CRITICAL while still open/active
            if sig["severity"] == NudgeSeverity.CRITICAL and existing.status not in (NudgeStatus.ESCALATED, NudgeStatus.IN_PROGRESS):
                prev = existing.status.value
                existing.status = NudgeStatus.ESCALATED
                existing.escalated_at = now
                existing.escalation_reason = "Auto-escalated to CRITICAL severity during re-evaluation."
                _log_audit(
                    db,
                    nudge_id=existing.id,
                    from_status=prev,
                    to_status=NudgeStatus.ESCALATED.value,
                    actor_user_id=actor_user_id,
                    actor_role="system",
                    note=existing.escalation_reason,
                    evidence=sig["evidence"],
                )
                escalated += 1

    # Auto-resolve any active rule-backed nudges whose triggering condition cleared!
    for n in existing_all:
        if n.status in ACTIVE_STATUSES and n.dedupe_key and n.dedupe_key not in seen_keys:
            prev = n.status.value
            n.status = NudgeStatus.RESOLVED
            n.resolved_at = now
            n.last_evaluated_at = now
            _log_audit(
                db,
                nudge_id=n.id,
                from_status=prev,
                to_status=NudgeStatus.RESOLVED.value,
                actor_user_id=actor_user_id,
                actor_role="system",
                note="Auto-resolved: triggering database condition is no longer true.",
            )
            auto_resolved += 1
        elif n.status in ACTIVE_STATUSES and not n.dedupe_key:
            # Retire superseded legacy Phase 3 seeded rows without rule dedupe_key
            prev = n.status.value
            n.status = NudgeStatus.RESOLVED
            n.resolved_at = now
            n.last_evaluated_at = now
            _log_audit(
                db,
                nudge_id=n.id,
                from_status=prev,
                to_status=NudgeStatus.RESOLVED.value,
                actor_user_id=actor_user_id,
                actor_role="system",
                note="Superseded by Phase 6 deterministic rule engine evaluation.",
            )
            auto_resolved += 1

    return {
        "created": created,
        "updated": updated,
        "escalated": escalated,
        "auto_resolved": auto_resolved,
    }


def evaluate_profile_nudges(
    db: Session,
    profile_id: int,
    *,
    actor_user_id: int | None = None,
    trigger: str = "workflow_change",
) -> dict[str, int]:
    """Lightweight single-profile re-evaluation invoked after targeted mutations."""
    profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.id == profile_id))
    if not profile or (profile.employee and profile.employee.account_status == "archived"):
        return {"created": 0, "updated": 0, "escalated": 0, "auto_resolved": 0}
    hr_user = db.scalar(select(User).where(User.role == UserRole.HR))
    user_map = {u.id: u.full_name for u in db.scalars(select(User)).all()}
    signals = _build_signals_for_profile(db, profile, hr_user.id if hr_user else None, user_map)
    counts = _apply_signals(db, signals, [profile.id], actor_user_id=actor_user_id, trigger=trigger)
    db.commit()
    return counts


def evaluate_all_nudges(
    db: Session,
    *,
    actor_user_id: int | None = None,
    trigger: str = "manual",
) -> dict[str, Any]:
    """Full idempotent transactional friction evaluation across active (non-archived) profiles."""
    profiles = [
        p for p in db.scalars(select(OnboardingProfile)).all()
        if p.employee and p.employee.account_status != "archived"
    ]
    if not profiles:
        return {"created": 0, "updated": 0, "escalated": 0, "auto_resolved": 0, "total_active": 0}

    hr_user = db.scalar(select(User).where(User.role == UserRole.HR))
    hr_lead_id = hr_user.id if hr_user else None
    user_map = {u.id: u.full_name for u in db.scalars(select(User)).all()}

    all_signals: list[dict[str, Any]] = []
    for p in profiles:
        all_signals.extend(_build_signals_for_profile(db, p, hr_lead_id, user_map))

    # Org-wide confidential feedback rule (no author identity exposed)
    low_fb_count = len(
        db.scalars(select(FeedbackSurvey).where(FeedbackSurvey.satisfaction_score <= 2)).all()
    )
    if low_fb_count >= 2:
        anchor = profiles[0]
        all_signals.append(
            {
                "profile_id": anchor.id,
                "task_id": None,
                "rule_id": "REPEATED_LOW_FEEDBACK",
                "dedupe_key": "org:REPEATED_LOW_FEEDBACK",
                "friction_type": "repeated_low_feedback",
                "title": f"Repeated low onboarding feedback ratings ({low_fb_count} responses)",
                "message": f"{low_fb_count} confidential feedback submissions were rated 2/5 or lower. Review anonymised HR feedback patterns.",
                "severity": NudgeSeverity.HIGH,
                "owner_type": OwnerType.HR,
                "responsible_owner_id": hr_lead_id,
                "recommended_action": "Review anonymised category ratings in HR Health & Feedback and investigate recurring friction.",
                "evidence": [f"{low_fb_count} submissions with satisfaction_score <= 2 (identities masked)."],
            }
        )

    counts = _apply_signals(
        db,
        all_signals,
        [p.id for p in profiles],
        actor_user_id=actor_user_id,
        trigger=trigger,
    )
    db.commit()

    active_total = sum(
        1 for n in db.scalars(select(SmartNudge)).all() if n.status in ACTIVE_STATUSES
    )
    logger.info("nudges.evaluated trigger=%s %s total_active=%d", trigger, counts, active_total)
    return {**counts, "total_active": active_total, "trigger": trigger, "evaluated_at": _utcnow().isoformat()}


def serialize_nudge_rich(
    n: SmartNudge,
    user_map: dict[int, str],
    profile_map: dict[int, OnboardingProfile],
) -> dict[str, Any]:
    p = profile_map.get(n.profile_id)
    is_org_wide = n.friction_type == "repeated_low_feedback"
    try:
        evidence = json.loads(n.evidence_json) if n.evidence_json else []
    except Exception:
        evidence = []
    return {
        "id": n.id,
        "rule_id": n.rule_id or n.friction_type.upper(),
        "friction_type": n.friction_type,
        "title": n.title,
        "message": n.message,
        "severity": n.severity.value,
        "status": n.status.value,
        "owner_type": n.owner_type.value,
        "responsible_owner_id": n.responsible_owner_id,
        "responsible_owner_name": user_map.get(n.responsible_owner_id) if n.responsible_owner_id else None,
        "employee_id": None if is_org_wide else (p.employee_id if p else None),
        "employee_name": "Organisation Cohort" if is_org_wide else (p.employee.full_name if p else None),
        "department": "All Departments" if is_org_wide else (p.employee.department.name if p else None),
        "task_id": n.task_id,
        "evidence": evidence,
        "recommended_action": n.recommended_action,
        "acknowledged_by_name": user_map.get(n.acknowledged_by_id) if n.acknowledged_by_id else None,
        "acknowledged_at": n.acknowledged_at.isoformat() if n.acknowledged_at else None,
        "resolved_by_name": user_map.get(n.resolved_by_id) if n.resolved_by_id else None,
        "resolved_at": n.resolved_at.isoformat() if n.resolved_at else None,
        "escalated_at": n.escalated_at.isoformat() if n.escalated_at else None,
        "escalation_reason": n.escalation_reason,
        "created_at": n.created_at.isoformat() if n.created_at else None,
        "last_evaluated_at": n.last_evaluated_at.isoformat() if n.last_evaluated_at else None,
    }


def _load_maps(db: Session) -> tuple[dict[int, str], dict[int, OnboardingProfile]]:
    user_map = {u.id: u.full_name for u in db.scalars(select(User)).all()}
    profile_map = {p.id: p for p in db.scalars(select(OnboardingProfile)).all()}
    return user_map, profile_map


def get_employee_notifications(db: Session, employee_user: User) -> dict[str, Any]:
    """Strictly employee-facing notifications only (excludes HR-only & manager-private alerts)."""
    profile = db.scalar(
        select(OnboardingProfile).where(OnboardingProfile.employee_id == employee_user.id)
    )
    if not profile:
        return {"active": [], "history": [], "counts": {"active": 0, "acknowledged": 0, "resolved": 0}}
    user_map, profile_map = _load_maps(db)
    nudges = db.scalars(
        select(SmartNudge)
        .where(
            SmartNudge.profile_id == profile.id,
            SmartNudge.owner_type == OwnerType.EMPLOYEE,
        )
        .order_by(SmartNudge.created_at.desc())
    ).all()
    items = [serialize_nudge_rich(n, user_map, profile_map) for n in nudges]
    active = [i for i in items if i["status"] in ("detected", "active", "open", "acknowledged", "in_progress", "escalated")]
    history = [i for i in items if i["status"] in ("resolved", "dismissed")]
    return {
        "active": active,
        "history": history,
        "counts": {
            "active": len(active),
            "acknowledged": sum(1 for i in active if i["status"] == "acknowledged"),
            "resolved": len(history),
        },
    }


def get_manager_nudges_summary(db: Session, manager_user: User) -> dict[str, Any]:
    profiles = db.scalars(
        select(OnboardingProfile).where(OnboardingProfile.manager_id == manager_user.id)
    ).all()
    profile_ids = [p.id for p in profiles]
    user_map, profile_map = _load_maps(db)
    nudges = db.scalars(
        select(SmartNudge)
        .where(
            SmartNudge.profile_id.in_(profile_ids),
            SmartNudge.friction_type != "repeated_low_feedback",
        )
        .order_by(SmartNudge.created_at.desc())
    ).all() if profile_ids else []
    items = [serialize_nudge_rich(n, user_map, profile_map) for n in nudges]
    active = [i for i in items if i["status"] in ("detected", "active", "open", "acknowledged", "in_progress", "escalated")]
    sev_counts = Counter(i["severity"] for i in active)
    return {
        "summary": {
            "total_active": len(active),
            "critical": sev_counts.get("critical", 0),
            "high": sev_counts.get("high", 0),
            "medium": sev_counts.get("medium", 0),
            "low": sev_counts.get("low", 0),
            "escalated": sum(1 for i in active if i["status"] == "escalated"),
            "manager_owned": sum(1 for i in active if i["owner_type"] == "manager"),
            "resolved": sum(1 for i in items if i["status"] == "resolved"),
        },
        "nudges": items,
    }


def get_hr_friction_summary(db: Session, scheduler_status: dict[str, Any]) -> dict[str, Any]:
    user_map, profile_map = _load_maps(db)
    nudges = db.scalars(select(SmartNudge).order_by(SmartNudge.created_at.desc())).all()
    items = [serialize_nudge_rich(n, user_map, profile_map) for n in nudges]
    active = [i for i in items if i["status"] in ("detected", "active", "open", "acknowledged", "in_progress", "escalated")]
    resolved = [n for n in nudges if n.status == NudgeStatus.RESOLVED and n.resolved_at and n.created_at]

    # Department distribution of active friction
    dept_counts: dict[str, int] = defaultdict(int)
    for i in active:
        dept_counts[i["department"] or "Unknown"] += 1
    dept_dist = [{"department": k, "active_friction": v} for k, v in sorted(dept_counts.items())]

    # Severity breakdown
    sev_counts = Counter(i["severity"] for i in active)
    sev_dist = [
        {"severity": s, "count": sev_counts.get(s, 0)}
        for s in ("critical", "high", "medium", "low")
    ]

    # Most frequent blockers (by rule_id)
    rule_counts = Counter(i["rule_id"] for i in active)
    top_blockers = [
        {"rule_id": rid, "count": cnt}
        for rid, cnt in rule_counts.most_common(6)
    ]

    # Average resolution time ONLY when real resolved timestamps exist
    avg_res_hours: float | None = None
    if resolved:
        durations = []
        for n in resolved:
            c_at = n.created_at.replace(tzinfo=timezone.utc) if n.created_at.tzinfo is None else n.created_at
            r_at = n.resolved_at.replace(tzinfo=timezone.utc) if n.resolved_at.tzinfo is None else n.resolved_at
            durations.append(max(0.0, (r_at - c_at).total_seconds() / 3600.0))
        avg_res_hours = round(sum(durations) / len(durations), 2)

    return {
        "metrics": {
            "active_friction_count": len(active),
            "critical_count": sev_counts.get("critical", 0),
            "high_count": sev_counts.get("high", 0),
            "escalated_count": sum(1 for i in active if i["status"] == "escalated"),
            "resolved_count": len([i for i in items if i["status"] == "resolved"]),
            "avg_resolution_hours": avg_res_hours,
        },
        "department_distribution": dept_dist,
        "severity_breakdown": sev_dist,
        "top_blockers": top_blockers,
        "escalated": [i for i in active if i["status"] == "escalated"],
        "nudges": items,
        "scheduler": scheduler_status,
        "data_note": "All friction metrics are calculated live from SQLite smart_nudges. Average resolution time shows null until resolved timestamps exist; no historical trends are fabricated.",
    }


def transition_nudge_status(
    db: Session,
    nudge_id: int,
    target_status_raw: str,
    actor: User,
    note: str | None = None,
    *,
    scope: str,
) -> dict[str, Any]:
    nudge = db.scalar(select(SmartNudge).where(SmartNudge.id == nudge_id))
    if not nudge:
        raise HTTPException(status_code=404, detail="Smart nudge not found.")

    profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.id == nudge.profile_id))

    # Strict RBAC scoping
    if scope == "employee":
        if not profile or profile.employee_id != actor.id or nudge.owner_type != OwnerType.EMPLOYEE:
            raise HTTPException(status_code=403, detail="Employees can only act on their own notifications.")
        if target_status_raw not in ("acknowledged", "in_progress"):
            raise HTTPException(status_code=403, detail="Employees may only acknowledge or mark notifications in progress.")
    elif scope == "manager":
        if not profile or profile.manager_id != actor.id or nudge.friction_type == "repeated_low_feedback":
            raise HTTPException(status_code=403, detail="Managers can only act on nudges for their assigned employees.")

    try:
        target = NudgeStatus(target_status_raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid nudge status '{target_status_raw}'.") from exc

    allowed = ALLOWED_TRANSITIONS.get(nudge.status, set())
    if target not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition nudge from '{nudge.status.value}' to '{target.value}'.",
        )

    now = _utcnow()
    prev = nudge.status.value
    nudge.status = target
    if target == NudgeStatus.ACKNOWLEDGED:
        nudge.acknowledged_by_id = actor.id
        nudge.acknowledged_at = now
    elif target == NudgeStatus.ESCALATED:
        nudge.escalated_at = now
        nudge.escalation_reason = note or f"Manually escalated by {actor.full_name}."
    elif target == NudgeStatus.RESOLVED:
        nudge.resolved_by_id = actor.id
        nudge.resolved_at = now

    _log_audit(
        db,
        nudge_id=nudge.id,
        from_status=prev,
        to_status=target.value,
        actor_user_id=actor.id,
        actor_role=actor.role.value,
        note=note or f"Status changed by {actor.full_name}.",
        evidence=json.loads(nudge.evidence_json) if nudge.evidence_json else None,
    )
    db.commit()
    db.refresh(nudge)
    user_map, profile_map = _load_maps(db)
    return serialize_nudge_rich(nudge, user_map, profile_map)


def get_nudge_audit_history(db: Session, nudge_id: int, actor: User) -> list[dict[str, Any]]:
    nudge = db.scalar(select(SmartNudge).where(SmartNudge.id == nudge_id))
    if not nudge:
        raise HTTPException(status_code=404, detail="Smart nudge not found.")
    profile = db.scalar(select(OnboardingProfile).where(OnboardingProfile.id == nudge.profile_id))

    if actor.role == UserRole.EMPLOYEE:
        if not profile or profile.employee_id != actor.id or nudge.owner_type != OwnerType.EMPLOYEE:
            raise HTTPException(status_code=403, detail="Not authorised to view this audit history.")
    elif actor.role == UserRole.MANAGER:
        if not profile or profile.manager_id != actor.id:
            raise HTTPException(status_code=403, detail="Not authorised to view this audit history.")

    user_map = {u.id: u.full_name for u in db.scalars(select(User)).all()}
    logs = db.scalars(
        select(NudgeAuditLog)
        .where(NudgeAuditLog.nudge_id == nudge_id)
        .order_by(NudgeAuditLog.created_at.desc(), NudgeAuditLog.id.desc())
    ).all()
    return [
        {
            "id": log.id,
            "from_status": log.from_status,
            "to_status": log.to_status,
            "actor_name": user_map.get(log.actor_user_id) if log.actor_user_id else "Rule Engine",
            "actor_role": log.actor_role,
            "note": log.note,
            "evidence": json.loads(log.evidence_snapshot_json) if log.evidence_snapshot_json else [],
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
