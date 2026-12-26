"""Export all ORM models so SQLAlchemy metadata registers every table."""

from app.models.enums import (
    DocumentStatus,
    HealthIndicator,
    InterventionStatus,
    NudgeSeverity,
    NudgeStatus,
    OnboardingPhase,
    OwnerType,
    ReviewType,
    TaskStatus,
    UserRole,
)
from app.models.intelligence import (
    FeedbackSurvey,
    Intervention,
    InterventionAuditLog,
    NudgeAuditLog,
    OnboardingMemoryTheme,
    PerformanceReview,
    SmartNudge,
)
from app.models.knowledge import (
    CopilotConversation,
    CopilotMessage,
    LearningProgress,
    PolicyResource,
)
from app.models.onboarding import (
    Goal,
    IntroductionRequest,
    Milestone,
    OnboardingAnnouncement,
    OnboardingDocument,
    OnboardingTask,
    ShadowingSession,
)
from app.models.organization import Department, OnboardingProfile, User

__all__ = [
    "CopilotConversation",
    "CopilotMessage",
    "Department",
    "DocumentStatus",
    "FeedbackSurvey",
    "Goal",
    "HealthIndicator",
    "Intervention",
    "InterventionAuditLog",
    "InterventionStatus",
    "IntroductionRequest",
    "LearningProgress",
    "Milestone",
    "NudgeAuditLog",
    "NudgeSeverity",
    "NudgeStatus",
    "OnboardingAnnouncement",
    "OnboardingDocument",
    "OnboardingMemoryTheme",
    "OnboardingPhase",
    "OnboardingProfile",
    "OnboardingTask",
    "OwnerType",
    "PerformanceReview",
    "PolicyResource",
    "ReviewType",
    "ShadowingSession",
    "SmartNudge",
    "TaskStatus",
    "User",
    "UserRole",
]
