from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.models.enums import HealthIndicator, OnboardingPhase, UserRole


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    users: Mapped[list["User"]] = relationship(back_populates="department")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), nullable=False, index=True)
    designation: Mapped[str] = mapped_column(String(120), nullable=False)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    department: Mapped["Department"] = relationship(back_populates="users")
    onboarding_profile: Mapped["OnboardingProfile | None"] = relationship(
        back_populates="employee",
        foreign_keys="OnboardingProfile.employee_id",
        uselist=False,
    )


class OnboardingProfile(Base):
    __tablename__ = "onboarding_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    buddy_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    current_phase: Mapped[OnboardingPhase] = mapped_column(
        SAEnum(OnboardingPhase), default=OnboardingPhase.DAY_1_30, nullable=False
    )
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    target_90_day_date: Mapped[date] = mapped_column(Date, nullable=False)
    scenario_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    health_status: Mapped[HealthIndicator] = mapped_column(
        SAEnum(HealthIndicator), default=HealthIndicator.ON_TRACK, nullable=False
    )
    manager_feedback_pending: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    employee: Mapped["User"] = relationship(
        back_populates="onboarding_profile", foreign_keys=[employee_id]
    )
    manager: Mapped["User | None"] = relationship(foreign_keys=[manager_id])
    buddy: Mapped["User | None"] = relationship(foreign_keys=[buddy_id])
    tasks: Mapped[list["OnboardingTask"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    milestones: Mapped[list["Milestone"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    documents: Mapped[list["OnboardingDocument"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    goals: Mapped[list["Goal"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
    shadowing_sessions: Mapped[list["ShadowingSession"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )
