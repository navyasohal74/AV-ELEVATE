"""Hiring Manager FastAPI routes protected by strict JWT + assignment RBAC."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import assert_self_manager, require_hr, require_manager_access
from app.db.database import get_db
from app.models import User
from app.schemas.manager_hr import (
    AssignableOwnerItem,
    BuddyAssignmentRequest,
    InterventionDecisionRequest,
    ManagerDirectoryItem,
    ManagerFeedbackRequest,
    ManagerGoalCreateRequest,
    ManagerGoalUpdateRequest,
    ManagerTaskUpdateRequest,
    NudgeStatusUpdateRequest,
    ShadowingCreateRequest,
    ShadowingUpdateRequest,
)
from app.services import intervention_service as int_svc
from app.services import manager_service as svc
from app.services import nudge_engine as nudge_eng

router = APIRouter(prefix="/manager", tags=["Hiring Manager"])


@router.get("/directory", response_model=list[ManagerDirectoryItem])
def get_managers_directory(
    _hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    """Restricted strictly to HR — managers and employees cannot enumerate all managers."""
    return svc.list_managers_directory(db)


@router.get("/buddy-candidates", response_model=list[AssignableOwnerItem])
def get_buddy_candidates(
    _mgr: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    return svc.list_buddy_candidates(db)


@router.get("/{manager_id}/overview")
def get_overview(
    manager_id: int,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.get_manager_overview(db, current_user.id)


@router.get("/{manager_id}/employees")
def get_assigned_employees(
    manager_id: int,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.get_manager_overview(db, current_user.id)["team"]


@router.get("/{manager_id}/employees/{employee_id}")
def get_employee_detail(
    manager_id: int,
    employee_id: int,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.get_assigned_employee_detail(db, current_user.id, employee_id)


@router.patch("/{manager_id}/employees/{employee_id}/tasks/{task_id}")
def update_task(
    manager_id: int,
    employee_id: int,
    task_id: int,
    body: ManagerTaskUpdateRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.update_manager_task(db, current_user.id, employee_id, task_id, body.status)


@router.post("/{manager_id}/employees/{employee_id}/goals", status_code=201)
def create_goal(
    manager_id: int,
    employee_id: int,
    body: ManagerGoalCreateRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.create_manager_goal(db, current_user.id, employee_id, body.model_dump())


@router.patch("/{manager_id}/employees/{employee_id}/goals/{goal_id}")
def update_goal(
    manager_id: int,
    employee_id: int,
    goal_id: int,
    body: ManagerGoalUpdateRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.update_manager_goal(
        db, current_user.id, employee_id, goal_id, body.model_dump(exclude_unset=True)
    )


@router.patch("/{manager_id}/employees/{employee_id}/buddy")
def update_buddy(
    manager_id: int,
    employee_id: int,
    body: BuddyAssignmentRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.assign_buddy(db, current_user.id, employee_id, body.buddy_id)


@router.post("/{manager_id}/employees/{employee_id}/shadowing", status_code=201)
def add_shadowing(
    manager_id: int,
    employee_id: int,
    body: ShadowingCreateRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.create_shadowing(db, current_user.id, employee_id, body.model_dump())


@router.patch("/{manager_id}/employees/{employee_id}/shadowing/{session_id}")
def patch_shadowing(
    manager_id: int,
    employee_id: int,
    session_id: int,
    body: ShadowingUpdateRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.update_shadowing(
        db, current_user.id, employee_id, session_id, body.model_dump(exclude_unset=True)
    )


@router.post("/{manager_id}/employees/{employee_id}/feedback", status_code=201)
def add_feedback(
    manager_id: int,
    employee_id: int,
    body: ManagerFeedbackRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return svc.add_manager_observation(db, current_user.id, employee_id, body.model_dump())


@router.patch("/{manager_id}/nudges/{nudge_id}")
def patch_nudge(
    manager_id: int,
    nudge_id: int,
    body: NudgeStatusUpdateRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return nudge_eng.transition_nudge_status(
        db,
        nudge_id,
        body.status,
        current_user,
        note=None,
        scope="manager",
    )


@router.post("/{manager_id}/interventions/{intervention_id}/decision")
def decide_intervention(
    manager_id: int,
    intervention_id: int,
    body: InterventionDecisionRequest,
    current_user: User = Depends(require_manager_access),
    db: Session = Depends(get_db),
):
    assert_self_manager(manager_id, current_user)
    return int_svc.decide_intervention_v2(
        db,
        intervention_id,
        action=body.action,
        actor=current_user,
        note=body.resolution_notes,
        owner_user_id=body.owner_user_id,
    )
