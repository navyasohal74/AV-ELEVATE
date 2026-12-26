"""Idempotent Phase 1 database seed script for AV Elevate (by AceVector).

Run manually with:
    python -m app.db.seed
"""

from datetime import date, timedelta
from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.models import (
    Department,
    HealthIndicator,
    OnboardingPhase,
    OnboardingProfile,
    User,
    UserRole,
)


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Departments
        dept_names = {
            "Technology": "Engineering, product development, and platform delivery.",
            "HR": "Talent acquisition, people operations, and onboarding governance.",
            "Customer Success": "Customer enablement, retention, and account health.",
        }
        departments: dict[str, Department] = {}
        for name, desc in dept_names.items():
            dept = db.scalar(select(Department).where(Department.name == name))
            if not dept:
                dept = Department(name=name, description=desc)
                db.add(dept)
                db.flush()
            departments[name] = dept

        # 2. Hiring Managers & HR Lead
        managers_spec = [
            ("Rahul Verma", "rahul.verma@elevate.local", UserRole.MANAGER, "Engineering Manager", "Technology"),
            ("Neha Kapoor", "neha.kapoor@elevate.local", UserRole.MANAGER, "Product Engineering Manager", "Technology"),
            ("Ananya Sharma", "ananya.sharma@elevate.local", UserRole.HR, "Head of People & Talent", "HR"),
            ("Vikram Singh", "vikram.singh@elevate.local", UserRole.MANAGER, "Customer Success Manager", "Customer Success"),
        ]
        users_by_name: dict[str, User] = {}
        for full_name, email, role, designation, dept_name in managers_spec:
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                user = User(
                    full_name=full_name,
                    email=email,
                    role=role,
                    designation=designation,
                    department_id=departments[dept_name].id,
                )
                db.add(user)
                db.flush()
            users_by_name[full_name] = user

        # 3. Specified New Joiners (5 employees)
        today = date.today()
        employees_spec = [
            {
                "full_name": "Aarav Mehta",
                "email": "aarav.mehta@elevate.local",
                "department": "Technology",
                "designation": "Software Engineer",
                "manager": "Rahul Verma",
                "progress": 75,
                "phase": OnboardingPhase.DAY_30_90,
                "days_elapsed": 52,
                "health": HealthIndicator.WATCH,
                "manager_feedback_pending": True,
                "scenario": "Technical training completed; manager feedback pending.",
            },
            {
                "full_name": "Priya Nair",
                "email": "priya.nair@elevate.local",
                "department": "Technology",
                "designation": "Product Engineer",
                "manager": "Neha Kapoor",
                "progress": 45,
                "phase": OnboardingPhase.DAY_1_30,
                "days_elapsed": 24,
                "health": HealthIndicator.ON_TRACK,
                "manager_feedback_pending": False,
                "scenario": "Job-specific training and role shadowing in progress.",
            },
            {
                "full_name": "Rohan Gupta",
                "email": "rohan.gupta@elevate.local",
                "department": "HR",
                "designation": "Talent Acquisition Associate",
                "manager": "Ananya Sharma",
                "progress": 90,
                "phase": OnboardingPhase.DAY_30_90,
                "days_elapsed": 81,
                "health": HealthIndicator.ON_TRACK,
                "manager_feedback_pending": False,
                "scenario": "Almost completed onboarding; 90-day milestone review approaching.",
            },
            {
                "full_name": "Sneha Iyer",
                "email": "sneha.iyer@elevate.local",
                "department": "HR",
                "designation": "People Operations Associate",
                "manager": "Ananya Sharma",
                "progress": 35,
                "phase": OnboardingPhase.DAY_1_30,
                "days_elapsed": 19,
                "health": HealthIndicator.AT_RISK,
                "manager_feedback_pending": False,
                "scenario": "POSH training and business orientation pending.",
            },
            {
                "full_name": "Kabir Malhotra",
                "email": "kabir.malhotra@elevate.local",
                "department": "Customer Success",
                "designation": "Customer Success Associate",
                "manager": "Vikram Singh",
                "progress": 60,
                "phase": OnboardingPhase.DAY_30_90,
                "days_elapsed": 40,
                "health": HealthIndicator.ON_TRACK,
                "manager_feedback_pending": False,
                "scenario": "Customer and product training completed; functional business overview pending.",
            },
        ]

        for spec in employees_spec:
            employee = db.scalar(select(User).where(User.email == spec["email"]))
            if not employee:
                employee = User(
                    full_name=spec["full_name"],
                    email=spec["email"],
                    role=UserRole.EMPLOYEE,
                    designation=spec["designation"],
                    department_id=departments[spec["department"]].id,
                )
                db.add(employee)
                db.flush()

            profile = db.scalar(
                select(OnboardingProfile).where(OnboardingProfile.employee_id == employee.id)
            )
            if not profile:
                start_dt = today - timedelta(days=spec["days_elapsed"])
                profile = OnboardingProfile(
                    employee_id=employee.id,
                    manager_id=users_by_name[spec["manager"]].id,
                    buddy_id=None,
                    current_phase=spec["phase"],
                    progress_percent=spec["progress"],
                    start_date=start_dt,
                    target_90_day_date=start_dt + timedelta(days=90),
                    scenario_summary=spec["scenario"],
                    health_status=spec["health"],
                    manager_feedback_pending=spec["manager_feedback_pending"],
                )
                db.add(profile)

        db.commit()
        print("AV Elevate seed completed successfully (departments, managers, 5 new joiners).")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
