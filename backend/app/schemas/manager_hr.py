from datetime import date, datetime
from pydantic import BaseModel, Field


class ManagerDirectoryItem(BaseModel):
    id: int
    full_name: str
    email: str
    designation: str
    department: str
    role: str
    assigned_count: int


class ManagerTaskUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed|NOT STARTED|IN PROGRESS|COMPLETED)$")


class ManagerGoalCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=800)
    goal_type: str = Field(default="role_expectation", pattern="^(role_expectation|personal_goal|skill|competency)$")
    phase: str = Field(default="day_30_90", pattern="^(pre_joining|day_1_30|day_30_90)$")
    target_date: date | None = None


class ManagerGoalUpdateRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(pending|in_progress|completed)$")
    progress_percent: int | None = Field(default=None, ge=0, le=100)
    discussion_notes: str | None = Field(default=None, max_length=1500)


class BuddyAssignmentRequest(BaseModel):
    buddy_id: int


class ShadowingCreateRequest(BaseModel):
    mentor_name: str = Field(..., min_length=2, max_length=120)
    topic: str = Field(..., min_length=3, max_length=200)
    scheduled_date: date | None = None
    notes: str | None = Field(default=None, max_length=800)


class ShadowingUpdateRequest(BaseModel):
    status: str | None = Field(default=None, pattern="^(pending|in_progress|completed)$")
    scheduled_date: date | None = None
    notes: str | None = Field(default=None, max_length=800)


class ManagerFeedbackRequest(BaseModel):
    observation: str = Field(..., min_length=3, max_length=1500)
    rating: int | None = Field(default=None, ge=1, le=5)
    review_type: str = Field(default="day_30", pattern="^(day_30|day_90)$")


class InterventionDecisionRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|reject|execute|resolve)$")
    owner_user_id: int | None = None
    resolution_notes: str | None = Field(default=None, max_length=1200)
    actor_user_id: int | None = None


class NudgeStatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(open|acknowledged|resolved|dismissed)$")


class AssignableOwnerItem(BaseModel):
    id: int
    full_name: str
    designation: str
    department: str
    role: str
    email: str


class InterventionItemResponse(BaseModel):
    id: int
    profile_id: int | None = None
    employee_id: int | None = None
    employee_name: str | None = None
    department: str | None = None
    nudge_id: int | None = None
    problem_summary: str
    context_investigation: str | None = None
    owner_type: str
    owner_user_id: int | None = None
    owner_name: str | None = None
    recommended_action: str
    requires_approval: bool
    status: str
    approved_by_name: str | None = None
    approved_at: datetime | None = None
    executed_at: datetime | None = None
    resolution_notes: str | None = None
    created_at: datetime
