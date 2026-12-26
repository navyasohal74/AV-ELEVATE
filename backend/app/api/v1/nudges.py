"""RBAC-protected Smart Nudges & Friction Detection APIs (Phase 6)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_hr, require_manager_access
from app.db.database import get_db
from app.models import User, UserRole
from app.schemas.nudges import NudgeActionRequest, SchedulerControlRequest
from app.services import nudge_engine as eng
from app.services.nudge_scheduler import scheduler

router = APIRouter(prefix="/nudges", tags=["Smart Nudges & Friction Detection"])


@router.get("/rules")
def get_rules(_user: User = Depends(get_current_user)):
    """Return the transparent deterministic rule catalogue."""
    return {"rules": eng.RULE_CATALOGUE}


@router.get("/employee")
def get_employee_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.EMPLOYEE:
        raise HTTPException(status_code=403, detail="Employee notifications are restricted to employee accounts.")
    return eng.get_employee_notifications(db, current_user)


@router.post("/employee/{nudge_id}/action")
def act_employee_nudge(
    nudge_id: int,
    body: NudgeActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.EMPLOYEE:
        raise HTTPException(status_code=403, detail="Employee accounts only.")
    return eng.transition_nudge_status(db, nudge_id, body.status, current_user, body.note, scope="employee")


@router.get("/manager")
def get_manager_nudges(
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    return eng.get_manager_nudges_summary(db, current_user)


@router.post("/manager/{nudge_id}/action")
def act_manager_nudge(
    nudge_id: int,
    body: NudgeActionRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    return eng.transition_nudge_status(db, nudge_id, body.status, current_user, body.note, scope="manager")


@router.get("/hr/summary")
def get_hr_friction(
    _hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return eng.get_hr_friction_summary(db, scheduler.status())


@router.post("/hr/{nudge_id}/action")
def act_hr_nudge(
    nudge_id: int,
    body: NudgeActionRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return eng.transition_nudge_status(db, nudge_id, body.status, current_user, body.note, scope="hr")


@router.post("/hr/evaluate")
def trigger_manual_evaluation(
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return eng.evaluate_all_nudges(db, actor_user_id=current_user.id, trigger="manual_hr")


@router.post("/hr/scheduler")
async def control_scheduler(
    body: SchedulerControlRequest,
    _hr: User = Depends(require_hr),
):
    if body.action == "start":
        return await scheduler.start()
    return await scheduler.stop()


@router.get("/{nudge_id}/audit")
def get_audit(
    nudge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"nudge_id": nudge_id, "history": eng.get_nudge_audit_history(db, nudge_id, current_user)}
