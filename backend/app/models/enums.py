from enum import Enum


class UserRole(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    HR = "hr"


class OnboardingPhase(str, Enum):
    PRE_JOINING = "pre_joining"
    DAY_1_30 = "day_1_30"
    DAY_30_90 = "day_30_90"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    OVERDUE = "overdue"


class OwnerType(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    HR = "hr"


class DocumentStatus(str, Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    REJECTED = "rejected"


class HealthIndicator(str, Enum):
    ON_TRACK = "on_track"
    WATCH = "watch"
    AT_RISK = "at_risk"


class ReviewType(str, Enum):
    DAY_30 = "day_30"
    DAY_90 = "day_90"


class NudgeSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NudgeStatus(str, Enum):
    DETECTED = "detected"
    ACTIVE = "active"
    OPEN = "open"  # Legacy alias treated identically to ACTIVE
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class InterventionStatus(str, Enum):
    DETECTED = "detected"
    INVESTIGATING = "investigating"
    AWAITING_APPROVAL = "awaiting_approval"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    RESOLVED = "resolved"
