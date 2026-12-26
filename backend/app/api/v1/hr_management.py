"""HR-only Employee Lifecycle Management API routes (no public signup)."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import require_hr
from app.db.database import get_db
from app.models import User
from app.schemas.hr_management import (
    ArchiveEmployeeRequest,
    CreateEmployeeRequest,
    ManagementMetaResponse,
    UpdateEmployeeRequest,
)
from app.services import employee_lifecycle_service as svc

router = APIRouter(
    prefix="/hr/management",
    tags=["HR Employee Management"],
    dependencies=[Depends(require_hr)],
)


@router.get("/meta", response_model=ManagementMetaResponse)
def get_meta(db: Session = Depends(get_db)):
    return svc.get_management_meta(db)


@router.get("/employees")
def list_employees(
    search: str | None = Query(default=None),
    department: str | None = Query(default=None),
    phase: str | None = Query(default=None),
    account_status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return svc.list_managed_employees(
        db,
        search=search,
        department=department,
        phase=phase,
        account_status=account_status,
    )


@router.post("/employees", status_code=status.HTTP_201_CREATED)
def create_employee(
    body: CreateEmployeeRequest,
    current_hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.create_employee_with_onboarding(
        db,
        actor_hr=current_hr,
        payload=body.model_dump(),
    )


@router.get("/employees/{employee_id}")
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    return svc.get_employee_lifecycle_detail(db, employee_id)


@router.patch("/employees/{employee_id}")
def update_employee(
    employee_id: int,
    body: UpdateEmployeeRequest,
    current_hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.update_employee_profile(
        db,
        employee_id=employee_id,
        payload=body.model_dump(exclude_unset=True),
        actor_hr=current_hr,
    )


@router.post("/employees/{employee_id}/activation-invite")
def reissue_invite(
    employee_id: int,
    current_hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.reissue_activation_invite(db, actor_hr=current_hr, employee_id=employee_id)


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return {"logs": svc.list_security_audit_logs(db, limit=limit)}


@router.get("/employees/{employee_id}/delete-eligibility")
def get_delete_eligibility(employee_id: int, db: Session = Depends(get_db)):
    return svc.evaluate_deletion_eligibility(db, employee_id)


@router.post("/employees/{employee_id}/archive")
def archive_employee(
    employee_id: int,
    body: ArchiveEmployeeRequest,
    current_hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.archive_employee(
        db,
        employee_id=employee_id,
        actor_hr=current_hr,
        reason=body.reason,
    )


@router.post("/employees/{employee_id}/restore")
def restore_employee(
    employee_id: int,
    current_hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.restore_employee(db, employee_id=employee_id, actor_hr=current_hr)


@router.delete("/employees/{employee_id}")
def delete_employee(
    employee_id: int,
    confirm_email: str = Query(..., min_length=5, max_length=180),
    current_hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.permanently_delete_employee(
        db,
        employee_id=employee_id,
        actor_hr=current_hr,
        confirm_email=confirm_email,
    )
