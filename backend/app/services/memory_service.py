"""Privacy-preserving Onboarding Memory service (Phase 7).

Aggregates recurring organisational onboarding patterns strictly from real SQLite
records (nudges, training status, shadowing, interventions, anonymised feedback).
- Zero fabricated insights.
- Enforces MIN_COHORT_SIZE = 2 before surfacing sensitive feedback or dept details.
- Masks all direct employee identifiers in organisation-wide memory.
- Clearly distinguishes: `verified_recurring`, `emerging_limited`, `ai_recommendation`.
"""

import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    FeedbackSurvey,
    Intervention,
    InterventionStatus,
    NudgeSeverity,
    OnboardingMemoryTheme,
    OnboardingProfile,
    ShadowingSession,
    SmartNudge,
    TaskStatus,
    User,
)
from app.services.gemini_service import GeminiError, generate_grounded_response

logger = logging.getLogger("avelevate.memory")

MIN_COHORT_SIZE = 2


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _upsert_theme(
    db: Session,
    *,
    theme_title: str,
    description: str,
    source_category: str,
    pattern_type: str,
    affected_department: str | None,
    occurrence_count: int,
    confidence_level: str,
    suppressed_small_cohort: bool,
    evidence: list[str],
    recommended_improvement: str,
    severity: NudgeSeverity,
) -> OnboardingMemoryTheme:
    existing = db.scalar(
        select(OnboardingMemoryTheme).where(OnboardingMemoryTheme.theme_title == theme_title)
    )
    now = _utcnow()
    if existing:
        existing.description = description
        existing.source_category = source_category
        existing.pattern_type = pattern_type
        existing.affected_department = affected_department
        existing.occurrence_count = occurrence_count
        existing.confidence_level = confidence_level
        existing.suppressed_small_cohort = suppressed_small_cohort
        existing.evidence_json = json.dumps(evidence)
        existing.recommended_improvement = recommended_improvement
        existing.severity = severity
        existing.last_detected_at = now
        return existing

    row = OnboardingMemoryTheme(
        theme_title=theme_title,
        description=description,
        source_category=source_category,
        pattern_type=pattern_type,
        aggregation_period="current_cohort",
        affected_department=affected_department,
        occurrence_count=occurrence_count,
        confidence_level=confidence_level,
        suppressed_small_cohort=suppressed_small_cohort,
        evidence_json=json.dumps(evidence),
        recommended_improvement=recommended_improvement,
        severity=severity,
        created_at=now,
        last_detected_at=now,
    )
    db.add(row)
    db.flush()
    return row


def refresh_onboarding_memory(db: Session, *, use_gemini: bool = False) -> dict[str, Any]:
    """Recompute organisational memory themes from live SQLite records without identifiers."""
    nudges = db.scalars(select(SmartNudge)).all()
    profiles = db.scalars(select(OnboardingProfile)).all()
    feedback = db.scalars(select(FeedbackSurvey)).all()
    interventions = db.scalars(select(Intervention)).all()
    shadowing = db.scalars(select(ShadowingSession)).all()
    users = {u.id: u for u in db.scalars(select(User)).all()}

    active_nudges = [
        n for n in nudges
        if n.status.value in ("detected", "active", "open", "acknowledged", "in_progress", "escalated")
    ]
    rule_counts = Counter(n.rule_id for n in active_nudges if n.rule_id)

    # 1. Dependency / blocker chains
    dep_cnt = rule_counts.get("TASK_DEPENDENCY_BLOCKED", 0)
    if dep_cnt > 0:
        _upsert_theme(
            db,
            theme_title="Recurring task dependency bottlenecks across onboarding phases",
            description=f"{dep_cnt} active onboarding tasks are waiting on incomplete prerequisite steps across the current cohort.",
            source_category="nudges",
            pattern_type="verified_recurring" if dep_cnt >= 3 else "emerging_limited",
            affected_department="Cross-Department",
            occurrence_count=dep_cnt,
            confidence_level="high" if dep_cnt >= 5 else "medium",
            suppressed_small_cohort=False,
            evidence=[f"{dep_cnt} active TASK_DEPENDENCY_BLOCKED signals across current cohort (names masked)."],
            recommended_improvement="Sequence prerequisite tasks earlier in Pre-Joining / Week 1 and tighten owner SLAs.",
            severity=NudgeSeverity.HIGH if dep_cnt >= 5 else NudgeSeverity.MEDIUM,
        )

    # 2. Mandatory compliance training delays
    posh_cnt = rule_counts.get("MANDATORY_TRAINING_PENDING", 0)
    if posh_cnt > 0:
        _upsert_theme(
            db,
            theme_title="Mandatory compliance training repeatedly delayed",
            description=f"{posh_cnt} joiner onboarding track(s) currently have incomplete mandatory POSH/compliance training.",
            source_category="training",
            pattern_type="verified_recurring" if posh_cnt >= 2 else "emerging_limited",
            affected_department="All Departments",
            occurrence_count=posh_cnt,
            confidence_level="high" if posh_cnt >= 2 else "low",
            suppressed_small_cohort=posh_cnt < MIN_COHORT_SIZE,
            evidence=[f"{posh_cnt} active MANDATORY_TRAINING_PENDING signal(s) (individual names masked)."],
            recommended_improvement="Introduce dedicated Day 5 compliance focus blocks and automated buddy reminders.",
            severity=NudgeSeverity.HIGH,
        )

    # 3. Manager feedback bottleneck
    fb_pending = sum(1 for p in profiles if p.manager_feedback_pending)
    overdue_mgr = sum(1 for n in active_nudges if n.owner_type.value == "manager" and n.rule_id in ("TASK_OVERDUE", "TASK_STALLED_IN_PROGRESS", "MISSING_MANAGER_FEEDBACK"))
    if fb_pending > 0 or overdue_mgr > 0:
        total_mgr_friction = fb_pending + overdue_mgr
        _upsert_theme(
            db,
            theme_title="Manager feedback & checkpoint delays are recurring bottlenecks",
            description=f"{total_mgr_friction} active manager-owned checkpoint or feedback signals detected across assigned cohorts.",
            source_category="nudges",
            pattern_type="verified_recurring" if total_mgr_friction >= 3 else "emerging_limited",
            affected_department="All Departments",
            occurrence_count=total_mgr_friction,
            confidence_level="high" if total_mgr_friction >= 3 else "medium",
            suppressed_small_cohort=False,
            evidence=[
                f"Manager feedback pending flags: {fb_pending}",
                f"Overdue/stalled manager-owned signals: {overdue_mgr}",
            ],
            recommended_improvement="Pre-book Day 15, Day 30, and Day 60 manager feedback holds automatically on Day 1.",
            severity=NudgeSeverity.HIGH,
        )

    # 4. Role-shadowing completion gap
    pending_shadow = sum(1 for s in shadowing if s.status != TaskStatus.COMPLETED)
    if pending_shadow > 0:
        _upsert_theme(
            db,
            theme_title="Role-shadowing sessions progressing slower than planned",
            description=f"{pending_shadow} of {len(shadowing)} scheduled role-shadowing sessions are not yet completed.",
            source_category="shadowing",
            pattern_type="verified_recurring" if pending_shadow >= 3 else "emerging_limited",
            affected_department="Cross-Department",
            occurrence_count=pending_shadow,
            confidence_level="medium" if len(shadowing) >= 4 else "low",
            suppressed_small_cohort=len(shadowing) < MIN_COHORT_SIZE,
            evidence=[f"{pending_shadow}/{len(shadowing)} shadowing sessions remain incomplete (individual names masked)."],
            recommended_improvement="Assign shadowing mentors during Week 1 and pair sessions with structured debrief prompts.",
            severity=NudgeSeverity.MEDIUM,
        )

    # 5. Confidential feedback aggregation WITH minimum cohort suppression
    if feedback:
        by_dept: dict[str, list[int]] = defaultdict(list)
        for fb in feedback:
            u = users.get(fb.employee_id)
            if u and u.department:
                by_dept[u.department.name].append(fb.satisfaction_score)
        suppressed = len(feedback) < MIN_COHORT_SIZE
        avg_sat = round(sum(f.satisfaction_score for f in feedback) / len(feedback), 2) if not suppressed else None
        desc = (
            f"Confidential feedback suppressed (< {MIN_COHORT_SIZE} contributing records) to protect respondent anonymity."
            if suppressed
            else f"Aggregated across {len(feedback)} confidential submission(s) with average satisfaction {avg_sat}/5."
        )
        _upsert_theme(
            db,
            theme_title="Confidential onboarding experience feedback trend",
            description=desc,
            source_category="feedback",
            pattern_type="emerging_limited" if len(feedback) < 4 else "verified_recurring",
            affected_department="Organisation-wide (Masked)",
            occurrence_count=len(feedback),
            confidence_level="low" if suppressed else ("medium" if len(feedback) < 5 else "high"),
            suppressed_small_cohort=suppressed,
            evidence=[
                f"Contributing records: {len(feedback)} (minimum threshold: {MIN_COHORT_SIZE})",
                "Direct identifiers & individual quotes withheld from org memory.",
            ],
            recommended_improvement="Continue collecting 30-day and 90-day surveys to strengthen longitudinal confidence.",
            severity=NudgeSeverity.LOW if (avg_sat is None or avg_sat >= 4) else NudgeSeverity.HIGH,
        )

    # 6. Intervention effectiveness theme (only when outcomes exist)
    resolved_int = sum(1 for i in interventions if i.status == InterventionStatus.RESOLVED)
    if resolved_int > 0 or len(interventions) >= 2:
        _upsert_theme(
            db,
            theme_title="Intervention governance activity & resolution tracking",
            description=f"{len(interventions)} structured intervention(s) tracked; {resolved_int} resolved so far.",
            source_category="interventions",
            pattern_type="emerging_limited" if resolved_int < 3 else "verified_recurring",
            affected_department="All Departments",
            occurrence_count=len(interventions),
            confidence_level="medium" if len(interventions) >= 3 else "low",
            suppressed_small_cohort=False,
            evidence=[f"Total interventions: {len(interventions)}", f"Resolved: {resolved_int}"],
            recommended_improvement="Review resolved vs pending interventions monthly to identify high-leverage programme fixes.",
            severity=NudgeSeverity.LOW,
        )

    # Optional Gemini programme recommendation (receives ONLY anonymised aggregates!)
    ai_rec_generated = False
    if use_gemini:
        themes_now = db.scalars(select(OnboardingMemoryTheme)).all()
        agg_payload = [
            {
                "theme": t.theme_title,
                "category": t.source_category,
                "count": t.occurrence_count,
                "confidence": t.confidence_level,
                "suppressed": t.suppressed_small_cohort,
            }
            for t in themes_now
        ]
        try:
            res = generate_grounded_response(
                system_instruction=(
                    "You are an HR Onboarding Programme Advisor. Using ONLY the anonymised aggregate "
                    "themes provided (no employee names exist), write one concise 2-sentence systemic "
                    "programme improvement recommendation."
                ),
                user_prompt=json.dumps(agg_payload, indent=2),
                temperature=0.2,
            )
            _upsert_theme(
                db,
                theme_title="AI-Generated Onboarding Programme Recommendation",
                description=res["text"].strip(),
                source_category="interventions",
                pattern_type="ai_recommendation",
                affected_department="Organisation-wide",
                occurrence_count=len(agg_payload),
                confidence_level="medium",
                suppressed_small_cohort=False,
                evidence=["Synthesised strictly from anonymised aggregated themes (zero PII sent to Gemini)."],
                recommended_improvement=res["text"].strip(),
                severity=NudgeSeverity.LOW,
            )
            ai_rec_generated = True
        except GeminiError as exc:
            logger.info("memory.gemini_skipped reason=%s", exc.detail)

    db.commit()
    return get_hr_memory_payload(db, ai_rec_generated=ai_rec_generated)


def _serialize_theme(t: OnboardingMemoryTheme) -> dict[str, Any]:
    try:
        evidence = json.loads(t.evidence_json) if t.evidence_json else []
    except Exception:
        evidence = []
    return {
        "id": t.id,
        "theme_title": t.theme_title,
        "description": t.description,
        "source_category": t.source_category,
        "pattern_type": t.pattern_type,
        "aggregation_period": t.aggregation_period,
        "affected_department": t.affected_department,
        "occurrence_count": t.occurrence_count,
        "confidence_level": t.confidence_level,
        "suppressed_small_cohort": t.suppressed_small_cohort,
        "evidence": evidence,
        "recommended_improvement": t.recommended_improvement,
        "severity": t.severity.value,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "last_detected_at": t.last_detected_at.isoformat() if t.last_detected_at else None,
    }


def get_hr_memory_payload(db: Session, *, ai_rec_generated: bool | None = None) -> dict[str, Any]:
    themes = db.scalars(
        select(OnboardingMemoryTheme).order_by(OnboardingMemoryTheme.occurrence_count.desc())
    ).all()
    profiles = db.scalars(select(OnboardingProfile)).all()
    dept_sizes = Counter(p.employee.department.name for p in profiles)

    # Department comparisons only where cohort size >= MIN_COHORT_SIZE
    dept_comparison = []
    for dept, size in sorted(dept_sizes.items()):
        if size < MIN_COHORT_SIZE:
            dept_comparison.append(
                {
                    "department": dept,
                    "cohort_size": size,
                    "suppressed": True,
                    "avg_progress": None,
                    "note": f"Suppressed (< {MIN_COHORT_SIZE} joiners) to prevent re-identification.",
                }
            )
        else:
            vals = [p.progress_percent for p in profiles if p.employee.department.name == dept]
            dept_comparison.append(
                {
                    "department": dept,
                    "cohort_size": size,
                    "suppressed": False,
                    "avg_progress": round(sum(vals) / len(vals)),
                    "note": "Aggregated across eligible cohort.",
                }
            )

    return {
        "privacy_policy": {
            "min_cohort_threshold": MIN_COHORT_SIZE,
            "identifiers_masked": True,
            "note": "Direct employee names and confidential raw comments are excluded from Onboarding Memory. Cohorts smaller than 2 are suppressed.",
        },
        "total_themes": len(themes),
        "verified_recurring_count": sum(1 for t in themes if t.pattern_type == "verified_recurring"),
        "emerging_count": sum(1 for t in themes if t.pattern_type == "emerging_limited"),
        "ai_recommendations_count": sum(1 for t in themes if t.pattern_type == "ai_recommendation"),
        "suppressed_count": sum(1 for t in themes if t.suppressed_small_cohort),
        "department_comparisons": dept_comparison,
        "themes": [_serialize_theme(t) for t in themes],
        "ai_rec_generated": ai_rec_generated,
    }


def get_manager_memory_tips(db: Session) -> list[dict[str, Any]]:
    """Managers see ONLY anonymised org-level verified patterns — zero feedback quotes or dept scores."""
    themes = db.scalars(
        select(OnboardingMemoryTheme).where(
            OnboardingMemoryTheme.pattern_type == "verified_recurring",
            OnboardingMemoryTheme.suppressed_small_cohort.is_(False),
            OnboardingMemoryTheme.source_category != "feedback",
        )
    ).all()
    return [
        {
            "theme_title": t.theme_title,
            "recommended_improvement": t.recommended_improvement,
            "severity": t.severity.value,
        }
        for t in themes
    ]
