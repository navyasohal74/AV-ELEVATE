"""Organisation-wide HR Intelligence FastAPI routes protected by strict HR RBAC."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_hr
from app.db.database import get_db
from app.models import User
from app.schemas.manager_hr import AssignableOwnerItem, InterventionDecisionRequest
from app.services import hr_service as hr_svc
from app.services import intervention_service as int_svc
from app.services import manager_service as mgr_svc

router = APIRouter(
    prefix="/hr",
    tags=["HR Intelligence"],
    dependencies=[Depends(require_hr)],
)


@router.get("/overview")
def get_overview(db: Session = Depends(get_db)):
    return hr_svc.get_hr_overview(db)


@router.get("/employees")
def get_employees(
    search: str | None = Query(default=None),
    department: str | None = Query(default=None),
    phase: str | None = Query(default=None),
    health: str | None = Query(default=None),
    sort_by: str = Query(default="full_name"),
    sort_dir: str = Query(default="asc"),
    db: Session = Depends(get_db),
):
    return hr_svc.get_hr_directory(
        db,
        search=search,
        department=department,
        phase=phase,
        health=health,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )


@router.get("/employees/{employee_id}/journey")
def get_employee_journey(employee_id: int, db: Session = Depends(get_db)):
    return hr_svc.get_hr_employee_journey(db, employee_id)


@router.get("/analytics")
def get_analytics(db: Session = Depends(get_db)):
    return hr_svc.get_hr_analytics(db)


@router.get("/health-indicators")
def get_health_indicators(db: Session = Depends(get_db)):
    return hr_svc.get_hr_health_indicators(db)


@router.get("/feedback-summary")
def get_feedback_summary(db: Session = Depends(get_db)):
    return hr_svc.get_hr_feedback_summary(db)


@router.get("/owners", response_model=list[AssignableOwnerItem])
def get_assignable_owners(db: Session = Depends(get_db)):
    return mgr_svc.list_buddy_candidates(db)


@router.get("/interventions")
def get_interventions(status: str | None = Query(default=None), db: Session = Depends(get_db)):
    return hr_svc.get_hr_interventions(db, status_filter=status)


@router.post("/interventions/{intervention_id}/decision")
def decide_intervention(
    intervention_id: int,
    body: InterventionDecisionRequest,
    current_user: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return int_svc.decide_intervention_v2(
        db,
        intervention_id,
        action=body.action,
        actor=current_user,
        note=body.resolution_notes,
        owner_user_id=body.owner_user_id,
    )
