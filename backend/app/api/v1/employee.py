"""Employee / New Joiner FastAPI routes protected by strict JWT + self-only RBAC."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import assert_self_employee, get_current_user, require_hr
from app.db.database import get_db
from app.models import User
from app.schemas.employee import (
    CompleteResourceRequest,
    CompleteResourceResponse,
    CreateGoalRequest,
    CreateIntroductionRequest,
    DevelopmentResponse,
    DocumentItemResponse,
    EmployeeOverviewResponse,
    EmployeeProfileResponse,
    EmployeeSummaryItem,
    FeedbackRecordResponse,
    FeedbackSubmissionRequest,
    GoalResponse,
    IntroductionRequestResponse,
    LearningResourceResponse,
    MilestoneResponse,
    PeopleResponse,
    PhaseGroupResponse,
    SurveySubmissionRequest,
    TaskItemResponse,
    TaskStatusUpdateRequest,
    TaskStatusUpdateResponse,
    UpdateGoalRequest,
)
from app.services import employee_service as svc

router = APIRouter(prefix="/employee", tags=["Employee Onboarding"])


@router.get("/directory", response_model=list[EmployeeSummaryItem])
def get_employee_directory(
    _hr: User = Depends(require_hr),
    db: Session = Depends(get_db),
):
    """Restricted strictly to HR — employees and managers cannot enumerate all joiners."""
    return svc.list_employee_directory(db)


@router.get("/{employee_id}/profile", response_model=EmployeeProfileResponse)
def get_profile(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.serialize_profile(profile)


@router.get("/{employee_id}/overview", response_model=EmployeeOverviewResponse)
def get_overview(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_overview_payload(db, profile)


@router.get("/{employee_id}/phases", response_model=list[PhaseGroupResponse])
def get_phases(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_phases_payload(db, profile)


@router.get("/{employee_id}/tasks", response_model=list[TaskItemResponse])
def get_tasks(
    employee_id: int,
    phase: str | None = Query(default=None),
    task_status: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_tasks_for_profile(db, profile, phase_filter=phase, status_filter=task_status)


@router.patch("/{employee_id}/tasks/{task_id}", response_model=TaskStatusUpdateResponse)
def patch_task_status(
    employee_id: int,
    task_id: int,
    body: TaskStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.update_task_status(db, profile, task_id, body.status)


@router.get("/{employee_id}/milestones", response_model=list[MilestoneResponse])
def get_milestones(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_milestones_for_profile(db, profile)


@router.get("/{employee_id}/documents", response_model=list[DocumentItemResponse])
def get_documents(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.list_documents(db, profile)


@router.post("/{employee_id}/documents/{document_id}/upload", response_model=DocumentItemResponse)
async def upload_document(
    employee_id: int,
    document_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return await svc.save_document_upload(db, profile, document_id, file)


@router.get("/{employee_id}/documents/{document_id}/download")
def download_document(
    employee_id: int,
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    file_path, doc = svc.resolve_document_path(db, current_user.id, document_id)
    return FileResponse(
        path=file_path,
        filename=doc.original_filename or file_path.name,
        media_type=doc.content_type or "application/octet-stream",
        content_disposition_type="attachment",
    )


@router.get("/{employee_id}/resources", response_model=list[LearningResourceResponse])
def get_resources(
    employee_id: int,
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    progress_status: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.list_learning_resources(
        db, profile, search=search, category=category, status_filter=progress_status
    )


@router.post("/{employee_id}/resources/{resource_id}/open")
def open_resource(
    employee_id: int,
    resource_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.mark_resource_opened(db, profile, resource_id)


@router.post("/{employee_id}/resources/{resource_id}/complete", response_model=CompleteResourceResponse)
def complete_resource(
    employee_id: int,
    resource_id: int,
    body: CompleteResourceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.complete_learning_resource(db, profile, resource_id, body.selected_option_index)


@router.get("/{employee_id}/people", response_model=PeopleResponse)
def get_people(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_people_payload(db, profile)


@router.post("/{employee_id}/people/introductions", response_model=IntroductionRequestResponse, status_code=201)
def request_introduction(
    employee_id: int,
    body: CreateIntroductionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.create_introduction_request(db, profile, body.model_dump())


@router.get("/{employee_id}/feedback/forms")
def get_feedback_forms(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_feedback_forms_and_history(db, profile)


@router.post("/{employee_id}/feedback", response_model=FeedbackRecordResponse, status_code=201)
def post_feedback(
    employee_id: int,
    body: FeedbackSubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.submit_feedback(db, profile, body.model_dump())


@router.get("/{employee_id}/surveys")
def get_surveys(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_surveys_payload(db, profile)


@router.post("/{employee_id}/surveys/{survey_stage}", response_model=FeedbackRecordResponse, status_code=201)
def post_survey(
    employee_id: int,
    survey_stage: str,
    body: SurveySubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.submit_survey(db, profile, survey_stage, body.model_dump())


@router.get("/{employee_id}/development", response_model=DevelopmentResponse)
def get_development(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_development_payload(db, profile)


@router.post("/{employee_id}/development/goals", response_model=GoalResponse, status_code=201)
def post_goal(
    employee_id: int,
    body: CreateGoalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.create_goal(db, profile, body.model_dump())


@router.patch("/{employee_id}/development/goals/{goal_id}", response_model=GoalResponse)
def patch_goal(
    employee_id: int,
    goal_id: int,
    body: UpdateGoalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.update_goal(db, profile, goal_id, body.model_dump(exclude_unset=True))


@router.get("/{employee_id}/copilot/context")
def get_copilot_context(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_self_employee(employee_id, current_user)
    profile = svc.get_employee_profile(db, current_user.id)
    return svc.get_copilot_context_payload(db, profile)


@router.post("/{employee_id}/copilot/message")
def post_copilot_message(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deprecated Phase 2 placeholder — use POST /api/v1/copilot/chat."""
    assert_self_employee(employee_id, current_user)
    svc.get_employee_profile(db, current_user.id)
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="This endpoint has been superseded by POST /api/v1/copilot/chat (live Gemini + FAISS RAG).",
    )
