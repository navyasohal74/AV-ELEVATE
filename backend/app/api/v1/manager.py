"""Hiring Manager FastAPI routes for Phase 3.

Permission-ready: every employee-specific endpoint checks manager assignment
so Phase 4 JWT auth simply replaces the `manager_id` path parameter.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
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
from app.services import manager_service as svc

router = APIRouter(prefix="/manager", tags=["Hiring Manager"])


@router.get("/directory", response_model=list[ManagerDirectoryItem])
def get_managers_directory(db: Session = Depends(get_db)):
    return svc.list_managers_directory(db)


@router.get("/buddy-candidates", response_model=list[AssignableOwnerItem])
def get_buddy_candidates(db: Session = Depends(get_db)):
    return svc.list_buddy_candidates(db)


@router.get("/{manager_id}/overview")
def get_overview(manager_id: int, db: Session = Depends(get_db)):
    return svc.get_manager_overview(db, manager_id)


@router.get("/{manager_id}/employees")
def get_assigned_employees(manager_id: int, db: Session = Depends(get_db)):
    return svc.get_manager_overview(db, manager_id)["team"]


@router.get("/{manager_id}/employees/{employee_id}")
def get_employee_detail(manager_id: int, employee_id: int, db: Session = Depends(get_db)):
    return svc.get_assigned_employee_detail(db, manager_id, employee_id)


@router.patch("/{manager_id}/employees/{employee_id}/tasks/{task_id}")
def update_task(
    manager_id: int,
    employee_id: int,
    task_id: int,
    body: ManagerTaskUpdateRequest,
    db: Session = Depends(get_db),
):
    return svc.update_manager_task(db, manager_id, employee_id, task_id, body.status)


@router.post("/{manager_id}/employees/{employee_id}/goals", status_code=201)
def create_goal(
    manager_id: int,
    employee_id: int,
    body: ManagerGoalCreateRequest,
    db: Session = Depends(get_db),
):
    return svc.create_manager_goal(db, manager_id, employee_id, body.model_dump())


@router.patch("/{manager_id}/employees/{employee_id}/goals/{goal_id}")
def update_goal(
    manager_id: int,
    employee_id: int,
    goal_id: int,
    body: ManagerGoalUpdateRequest,
    db: Session = Depends(get_db),
):
    return svc.update_manager_goal(db, manager_id, employee_id, goal_id, body.model_dump(exclude_unset=True))


@router.patch("/{manager_id}/employees/{employee_id}/buddy")
def update_buddy(
    manager_id: int,
    employee_id: int,
    body: BuddyAssignmentRequest,
    db: Session = Depends(get_db),
):
    return svc.assign_buddy(db, manager_id, employee_id, body.buddy_id)


@router.post("/{manager_id}/employees/{employee_id}/shadowing", status_code=201)
def add_shadowing(
    manager_id: int,
    employee_id: int,
    body: ShadowingCreateRequest,
    db: Session = Depends(get_db),
):
    return svc.create_shadowing(db, manager_id, employee_id, body.model_dump())


@router.patch("/{manager_id}/employees/{employee_id}/shadowing/{session_id}")
def patch_shadowing(
    manager_id: int,
    employee_id: int,
    session_id: int,
    body: ShadowingUpdateRequest,
    db: Session = Depends(get_db),
):
    return svc.update_shadowing(db, manager_id, employee_id, session_id, body.model_dump(exclude_unset=True))


@router.post("/{manager_id}/employees/{employee_id}/feedback", status_code=201)
def add_feedback(
    manager_id: int,
    employee_id: int,
    body: ManagerFeedbackRequest,
    db: Session = Depends(get_db),
):
    return svc.add_manager_observation(db, manager_id, employee_id, body.model_dump())


@router.patch("/{manager_id}/nudges/{nudge_id}")
def patch_nudge(
    manager_id: int,
    nudge_id: int,
    body: NudgeStatusUpdateRequest,
    db: Session = Depends(get_db),
):
    return svc.update_nudge_status(db, manager_id, nudge_id, body.status)


@router.post("/{manager_id}/interventions/{intervention_id}/decision")
def decide_intervention(
    manager_id: int,
    intervention_id: int,
    body: InterventionDecisionRequest,
    db: Session = Depends(get_db),
):
    return svc.decide_intervention(
        db,
        intervention_id,
        body.model_dump(exclude_unset=True),
        restrict_to_manager_id=manager_id,
    )
