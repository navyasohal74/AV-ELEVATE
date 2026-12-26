"""RBAC-protected Onboarding Memory APIs (Phase 7)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_hr, require_manager_access
from app.db.database import get_db
from app.models import User
from app.schemas.interventions import MemoryRefreshRequest
from app.services import memory_service as svc

router = APIRouter(prefix="/memory", tags=["Onboarding Memory"])


@router.get("/hr")
def get_hr_memory(_hr: User = Depends(require_hr), db: Session = Depends(get_db)):
    return svc.get_hr_memory_payload(db)


@router.post("/hr/refresh")
def refresh_hr_memory(
    body: MemoryRefreshRequest,
    _hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    return svc.refresh_onboarding_memory(db, use_gemini=body.use_gemini)


@router.get("/manager")
def get_manager_memory(
    _mgr: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    return {"org_guidelines": svc.get_manager_memory_tips(db)}
