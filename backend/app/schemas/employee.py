from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, Field


class EmployeeSummaryItem(BaseModel):
    id: int
    full_name: str
    email: str
    designation: str
    department: str
    progress_percent: int
    current_phase: str
    health_status: str


class ContactCard(BaseModel):
    id: int | None = None
    full_name: str
    email: str
    designation: str
    department: str | None = None
    relation_type: str | None = None


class EmployeeProfileResponse(BaseModel):
    id: int
    profile_id: int
    full_name: str
    email: str
    designation: str
    department: str
    department_description: str | None = None
    current_phase: str
    current_phase_label: str
    progress_percent: int
    start_date: date
    target_90_day_date: date
    days_elapsed: int
    days_remaining: int
    health_status: str
    scenario_summary: str | None = None
    manager_feedback_pending: bool
    manager: ContactCard | None = None
    buddy: ContactCard | None = None


class TaskItemResponse(BaseModel):
    id: int
    title: str
    description: str | None = None
    phase: str
    phase_label: str
    category: str
    status: str  # pending | in_progress | completed
    status_label: str  # NOT STARTED | IN PROGRESS | COMPLETED
    owner_type: str
    responsible_name: str | None = None
    is_mandatory: bool
    employee_editable: bool
    why_it_matters: str | None = None
    depends_on_task_id: int | None = None
    depends_on_task_title: str | None = None
    dependency_met: bool = True
    due_date: date | None = None
    completed_at: datetime | None = None


class TaskStatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed|NOT STARTED|IN PROGRESS|COMPLETED)$")


class TaskStatusUpdateResponse(BaseModel):
    task: TaskItemResponse
    overall_progress_percent: int
    completed_tasks: int
    total_tasks: int


class MilestoneResponse(BaseModel):
    id: int
    title: str
    phase: str
    phase_label: str
    target_day: int
    due_date: date | None = None
    status: str
    status_label: str
    completed_at: datetime | None = None


class PhaseGroupResponse(BaseModel):
    phase: str
    label: str
    window: str
    description: str
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    pending_tasks: int
    progress_percent: int
    tasks: list[TaskItemResponse]
    milestones: list[MilestoneResponse]


class AnnouncementResponse(BaseModel):
    id: int
    title: str
    body: str
    category: str
    department_scope: str | None = None
    published_at: datetime


class RecommendationItem(BaseModel):
    title: str
    reason: str
    priority: str  # high | medium | low
    action_label: str
    action_path: str


class EmployeeOverviewResponse(BaseModel):
    profile: EmployeeProfileResponse
    stats: dict[str, int]
    next_milestone: MilestoneResponse | None = None
    upcoming_activities: list[TaskItemResponse]
    pending_activities: list[TaskItemResponse]
    completed_activities: list[TaskItemResponse]
    phase_summaries: list[dict[str, Any]]
    announcements: list[AnnouncementResponse]
    recommendations: list[RecommendationItem]


class DocumentItemResponse(BaseModel):
    id: int
    title: str
    doc_type: str
    description: str | None = None
    is_required: bool
    status: str
    original_filename: str | None = None
    content_type: str | None = None
    file_size_bytes: int | None = None
    submitted_at: datetime | None = None
    updated_at: datetime
    download_url: str | None = None


class LearningResourceResponse(BaseModel):
    id: int
    title: str
    category: str
    resource_type: str
    department_scope: str | None = None
    role_scope: str | None = None
    duration_minutes: int
    is_mandatory: bool
    summary: str | None = None
    content: str
    knowledge_check_question: str | None = None
    knowledge_check_options: list[str] = []
    progress_status: str  # not_started | in_progress | completed
    opened_at: datetime | None = None
    knowledge_check_passed: bool = False
    completed_at: datetime | None = None


class CompleteResourceRequest(BaseModel):
    selected_option_index: int | None = None


class CompleteResourceResponse(BaseModel):
    resource_id: int
    progress_status: str
    knowledge_check_passed: bool
    completed_at: datetime | None = None
    message: str


class ShadowingContactResponse(BaseModel):
    id: int
    mentor_name: str
    topic: str
    scheduled_date: date | None = None
    status: str
    notes: str | None = None


class IntroductionRequestResponse(BaseModel):
    id: int
    contact_name: str
    contact_role: str
    contact_email: str | None = None
    relation_type: str
    preferred_date: date | None = None
    note: str | None = None
    status: str
    created_at: datetime


class CreateIntroductionRequest(BaseModel):
    contact_name: str = Field(..., min_length=2, max_length=120)
    contact_role: str = Field(..., min_length=2, max_length=120)
    contact_email: str | None = Field(default=None, max_length=180)
    relation_type: str = Field(..., pattern="^(manager|buddy|team|shadowing)$")
    preferred_date: date | None = None
    note: str | None = Field(default=None, max_length=500)


class PeopleResponse(BaseModel):
    department: str
    manager: ContactCard | None = None
    buddy: ContactCard | None = None
    buddy_intro_status: str
    team_members: list[ContactCard]
    shadowing_contacts: list[ShadowingContactResponse]
    introduction_requests: list[IntroductionRequestResponse]


class FeedbackSubmissionRequest(BaseModel):
    feedback_type: str = Field(..., pattern="^(general|manager|buddy|learning)$")
    satisfaction_score: int = Field(..., ge=1, le=5)
    clarity_score: int = Field(..., ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1500)
    responses: dict[str, Any] = Field(default_factory=dict)


class SurveySubmissionRequest(BaseModel):
    satisfaction_score: int = Field(..., ge=1, le=5)
    clarity_score: int = Field(..., ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)
    responses: dict[str, Any] = Field(default_factory=dict)


class FeedbackRecordResponse(BaseModel):
    id: int
    feedback_type: str
    survey_stage: str
    satisfaction_score: int
    clarity_score: int
    comment: str | None = None
    is_confidential: bool
    submitted_at: datetime


class GoalResponse(BaseModel):
    id: int
    title: str
    description: str | None = None
    goal_type: str
    phase: str
    phase_label: str
    status: str
    status_label: str
    progress_percent: int
    target_date: date | None = None
    self_reflection: str | None = None
    discussion_notes: str | None = None
    employee_editable: bool


class CreateGoalRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=800)
    goal_type: str = Field(default="personal_goal", pattern="^(personal_goal|skill|competency|role_expectation)$")
    phase: str = Field(default="day_30_90", pattern="^(pre_joining|day_1_30|day_30_90)$")
    target_date: date | None = None


class UpdateGoalRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(pending|in_progress|completed)$")
    progress_percent: int | None = Field(default=None, ge=0, le=100)
    self_reflection: str | None = Field(default=None, max_length=1500)
    discussion_notes: str | None = Field(default=None, max_length=1500)


class DevelopmentResponse(BaseModel):
    employee_name: str
    designation: str
    department: str
    average_progress: int
    goals: list[GoalResponse]
    recommended_learning: list[dict[str, Any]]
