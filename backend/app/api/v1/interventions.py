"""RBAC-protected Agentic Intervention Engine APIs (Phase 7)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_hr, require_manager_access
from app.db.database import get_db
from app.models import User, UserRole
from app.schemas.interventions import InterventionDecisionV2Request, ProposeInterventionRequest
from app.services import intervention_service as svc

router = APIRouter(prefix="/interventions", tags=["Agentic Interventions"])


@router.get("/employee")
def get_employee_actions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.EMPLOYEE:
        raise HTTPException(status_code=403, detail="Employee support view is restricted to employee accounts.")
    return {"support_actions": svc.get_employee_support_actions(db, current_user)}


@router.get("/manager")
def get_manager_queue(
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    return svc.get_manager_interventions(db, current_user)


@router.get("/hr/summary")
def get_hr_summary(
    status: str | None = Query(default=None),
    _hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.get_hr_interventions_summary(db, status_filter=status)


@router.post("/propose", status_code=201)
def propose_from_nudge(
    body: ProposeInterventionRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    return svc.propose_intervention_from_nudge(
        db, body.nudge_id, current_user, use_gemini=body.use_gemini
    )


@router.post("/{intervention_id}/decision")
def decide(
    intervention_id: int,
    body: InterventionDecisionV2Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.decide_intervention_v2(
        db,
        intervention_id,
        action=body.action,
        actor=current_user,
        note=body.note,
        owner_user_id=body.owner_user_id,
    )


@router.get("/{intervention_id}/audit")
def get_audit(
    intervention_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"intervention_id": intervention_id, "history": svc.get_intervention_audit(db, intervention_id, current_user)}
