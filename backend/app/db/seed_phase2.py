"""Idempotent Phase 2 seed script for AV Elevate (by AceVector).

Preserves all Phase 1 records (departments, managers, 5 new joiners) and adds:
- Realistic onboarding buddies & department peers
- 20 role-specific onboarding tasks per employee whose completion counts match
  the exact required progress percentages:
    Aarav Mehta  = 15 / 20 (75%)
    Priya Nair   =  9 / 20 (45%)
    Rohan Gupta    = 18 / 20 (90%)
    Sneha Iyer   =  7 / 20 (35%)
    Kabir Malhotra     = 12 / 20 (60%)
- Milestones (including Go-live readiness)
- Required joining documents per employee
- Approved policies, POSH training & role-specific learning resources with knowledge checks
- Role-shadowing sessions & introduction requests
- Role-specific development goals & expectations
- Onboarding announcements

Run with:
    python -m app.db.seed_phase2
"""

import json
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.db.migrations import ensure_additive_columns
from app.db.seed import seed_database as seed_phase1
from app.models import (
    Department,
    DocumentStatus,
    Goal,
    IntroductionRequest,
    LearningProgress,
    Milestone,
    OnboardingAnnouncement,
    OnboardingDocument,
    OnboardingPhase,
    OnboardingProfile,
    OnboardingTask,
    OwnerType,
    PolicyResource,
    ShadowingSession,
    TaskStatus,
    User,
    UserRole,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_buddies(db, departments: dict[str, Department]) -> dict[str, User]:
    """Create onboarding buddies / team peers without touching the 5 new joiners."""
    buddies_spec = [
        ("Siddharth Joshi", "siddharth.joshi@elevate.local", "Senior Software Engineer", "Technology"),
        ("Divya Menon", "divya.menon@elevate.local", "Senior Product Engineer", "Technology"),
        ("Kunal Bansal", "kunal.bansal@elevate.local", "People Partner", "HR"),
        ("Tanvi Deshmukh", "tanvi.deshmukh@elevate.local", "Senior Customer Success Manager", "Customer Success"),
    ]
    result: dict[str, User] = {}
    for full_name, email, designation, dept_name in buddies_spec:
        user = db.scalar(select(User).where(User.email == email))
        if not user:
            user = User(
                full_name=full_name,
                email=email,
                role=UserRole.EMPLOYEE,
                designation=designation,
                department_id=departments[dept_name].id,
            )
            db.add(user)
            db.flush()
        result[full_name] = user
    return result


# Exact 20-task template across 3 phases (100% / 20 = 5% per task — exact integers!)
BASE_TASK_BLUEPRINT = [
    # Phase 1: Pre-Joining (6 tasks)
    (OnboardingPhase.PRE_JOINING, "Documentation", "Submit signed offer letter, ID proofs, and pre-joining paperwork.", "compliance", OwnerType.EMPLOYEE, True, -10, "Ensures payroll, background verification, and Day 1 access can be provisioned without delay.", None),
    (OnboardingPhase.PRE_JOINING, "Welcome communication", "Read welcome kit, Day 1 schedule, and workplace orientation guide.", "orientation", OwnerType.EMPLOYEE, True, -7, "Helps you arrive on Day 1 knowing where to go, who to meet, and what to expect.", None),
    (OnboardingPhase.PRE_JOINING, "Manager briefing", "Review initial role brief and first-week focus notes from your manager.", "alignment", OwnerType.MANAGER, False, -5, "Sets clear expectations before Day 1 so your first week feels purposeful.", 1),
    (OnboardingPhase.PRE_JOINING, "Success measures", "Acknowledge 30 / 60 / 90-day onboarding outcomes.", "alignment", OwnerType.EMPLOYEE, True, -3, "Creates shared clarity on what great ramp-up looks like in your role.", 2),
    (OnboardingPhase.PRE_JOINING, "Buddy introduction", "Connect with your assigned onboarding buddy via welcome email.", "people", OwnerType.EMPLOYEE, True, -2, "Gives you a trusted peer for day-to-day questions outside formal reviews.", None),
    (OnboardingPhase.PRE_JOINING, "Joining readiness", "Confirm laptop, work email, and building/remote access readiness.", "setup", OwnerType.HR, False, -1, "Prevents lost productivity on Day 1 due to missing tools or credentials.", 0),
    # Phase 2: Day 1–30 (9 tasks; Go-live readiness tracked as Phase 2 capstone milestone too)
    (OnboardingPhase.DAY_1_30, "Joining essentials", "Complete Day 1 HR induction, payroll setup, and emergency contacts.", "compliance", OwnerType.EMPLOYEE, True, 2, "Completes statutory employment records and benefits enrollment.", 5),
    (OnboardingPhase.DAY_1_30, "Business orientation", "Attend company mission, vision, values, and operating model session.", "orientation", OwnerType.EMPLOYEE, True, 5, "Connects your daily work to AceVector's customer outcomes and priorities.", 6),
    (OnboardingPhase.DAY_1_30, "Systems setup", "Configure core workplace tools, SSO, Slack/email, and security MFA.", "setup", OwnerType.EMPLOYEE, True, 4, "Unlocks secure access to team documentation, codebases, and workflows.", 6),
    (OnboardingPhase.DAY_1_30, "Team introductions", "Meet immediate teammates and key cross-functional collaborators.", "people", OwnerType.EMPLOYEE, True, 8, "Builds relationships early so asking for context feels effortless.", 6),
    (OnboardingPhase.DAY_1_30, "POSH training", "Complete mandatory Prevention of Sexual Harassment (POSH) training module.", "compliance", OwnerType.EMPLOYEE, True, 12, "Legal compliance requirement and cornerstone of a safe, respectful workplace.", 6),
    (OnboardingPhase.DAY_1_30, "Company policy training", "Review Code of Conduct, Information Security, and Leave Policies.", "compliance", OwnerType.EMPLOYEE, True, 14, "Clarifies workplace norms, security expectations, and employee rights.", 10),
    (OnboardingPhase.DAY_1_30, "Job-specific learning", "Complete core role-specific technical or functional training track.", "learning", OwnerType.EMPLOYEE, True, 21, "Builds the hands-on capability required to deliver independently.", 8),
    (OnboardingPhase.DAY_1_30, "Role shadowing", "Observe live team workflows and shadow an experienced peer.", "shadowing", OwnerType.EMPLOYEE, True, 24, "Bridges theory and real execution by showing tacit team habits and edge cases.", 12),
    (OnboardingPhase.DAY_1_30, "Business overview", "Complete functional business overview across partner teams.", "orientation", OwnerType.EMPLOYEE, True, 28, "Helps you understand upstream/downstream dependencies across departments.", 7),
    # Phase 3: Day 30–90 (5 tasks)
    (OnboardingPhase.DAY_30_90, "30-day experience survey", "Submit confidential 30-day onboarding experience survey.", "feedback", OwnerType.EMPLOYEE, True, 32, "Surfaces early friction points so HR and managers can remove blockers quickly.", 14),
    (OnboardingPhase.DAY_30_90, "Skip-level discussion", "Complete skip-level alignment check-in with department leader.", "alignment", OwnerType.MANAGER, False, 45, "Provides broader strategic context and an independent channel for feedback.", 15),
    (OnboardingPhase.DAY_30_90, "Role alignment discussion", "Review role expectations, technical/functional feedback, and 60–90 day goals.", "alignment", OwnerType.MANAGER, False, 55, "Ensures mutual clarity between strengths, growth areas, and team roadmap.", 15),
    (OnboardingPhase.DAY_30_90, "90-day milestone review", "Complete formal 90-day onboarding milestone review with manager.", "review", OwnerType.MANAGER, False, 85, "Marks completion of onboarding and calibrates ongoing growth plan.", 17),
    (OnboardingPhase.DAY_30_90, "90-day experience survey", "Submit confidential 90-day onboarding experience survey.", "feedback", OwnerType.EMPLOYEE, True, 90, "Feeds recurring insights into AV Elevate's Onboarding Memory.", 18),
]

ROLE_CUSTOM_TITLES = {
    "Aarav Mehta": {
        "Job-specific learning": "Technical training & engineering stack onboarding",
        "Role shadowing": "Code review & production release shadowing",
        "Business overview": "Platform architecture & product domain overview",
        "Role alignment discussion": "Manager feedback on technical training & role alignment",
    },
    "Priya Nair": {
        "Job-specific learning": "Product engineering & design-system training",
        "Role shadowing": "Sprint planning & product discovery shadowing",
        "Business overview": "Customer journey & product metrics overview",
    },
    "Rohan Gupta": {
        "Job-specific learning": "ATS workflow & structured interviewing training",
        "Role shadowing": "Live candidate screening & debrief shadowing",
        "Business overview": "Hiring plan & department workforce overview",
    },
    "Sneha Iyer": {
        "Job-specific learning": "HRIS & employee lifecycle operations training",
        "Role shadowing": "Onboarding ops & policy helpdesk shadowing",
        "Business overview": "People strategy & functional business orientation",
    },
    "Kabir Malhotra": {
        "Job-specific learning": "Customer & product training certification",
        "Role shadowing": "QBR & customer escalation shadowing",
        "Business overview": "Functional business & revenue retention overview",
    },
}

# Exact status indices per employee to reflect their exact scenario & exact percentage:
# Index 0..19 -> TaskStatus.COMPLETED / IN_PROGRESS / PENDING
EMPLOYEE_TASK_STATES = {
    # 15 / 20 = 75% — Technical training completed; manager feedback pending
    "Aarav Mehta": {
        "completed": set(range(0, 15)),
        "in_progress": {15},
        # 16, 17 (manager feedback/role alignment pending!), 18, 19 remain NOT STARTED
    },
    # 9 / 20 = 45% — Job-specific training and role shadowing in progress
    "Priya Nair": {
        "completed": {0, 1, 2, 3, 4, 5, 6, 8, 9},
        "in_progress": {12, 13},  # Job-specific learning & role shadowing in progress
    },
    # 18 / 20 = 90% — Almost completed onboarding; 90-day milestone review approaching
    "Rohan Gupta": {
        "completed": set(range(0, 18)),
        "in_progress": {18},  # 90-day milestone review approaching
    },
    # 7 / 20 = 35% — POSH training and business orientation pending
    "Sneha Iyer": {
        "completed": {0, 1, 2, 3, 4, 5, 6},
        "in_progress": {8},  # systems setup in progress; POSH (10) & business orientation (7) NOT STARTED
    },
    # 12 / 20 = 60% — Customer and product training completed; functional business overview pending
    "Kabir Malhotra": {
        "completed": {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12},  # includes customer & product training (12)
        "in_progress": {13},  # business overview (14) remains NOT STARTED / pending
    },
}

BUDDY_MAP = {
    "Aarav Mehta": "Siddharth Joshi",
    "Priya Nair": "Divya Menon",
    "Rohan Gupta": "Kunal Bansal",
    "Sneha Iyer": "Kunal Bansal",
    "Kabir Malhotra": "Tanvi Deshmukh",
}


def _seed_learning_resources(db) -> None:
    resources = [
        {
            "title": "Code of Conduct & Workplace Ethics",
            "category": "Company Policies",
            "resource_type": "policy",
            "department_scope": None,
            "role_scope": None,
            "duration_minutes": 20,
            "is_mandatory": True,
            "summary": "Core behavioural principles, integrity standards, conflict-of-interest guidance, and escalation pathways.",
            "content": (
                "AV Elevate operates on trust, accountability, and mutual respect. Every team member must safeguard "
                "confidential company and customer data, avoid undisclosed conflicts of interest, treat colleagues "
                "and candidates fairly, and escalate concerns promptly through their manager or People Operations. "
                "Gifts or favours from vendors exceeding INR 2,500 must be declared to Compliance within five business days."
            ),
            "question": "What should you do if a vendor offers you a gift worth more than INR 2,500?",
            "options": [
                "Accept it privately without telling anyone",
                "Declare it to Compliance within five business days",
                "Share it equally with your immediate team",
            ],
            "answer": 1,
        },
        {
            "title": "POSH Awareness & Respectful Workplace",
            "category": "POSH Learning",
            "resource_type": "training",
            "department_scope": None,
            "role_scope": None,
            "duration_minutes": 35,
            "is_mandatory": True,
            "summary": "Mandatory training on preventing workplace harassment, bystander responsibility, and ICC reporting channels.",
            "content": (
                "Under the Prevention of Sexual Harassment (POSH) policy, AV Elevate maintains a zero-tolerance stance "
                "toward unwelcome verbal, non-verbal, digital, or physical conduct creating a hostile work environment. "
                "The Internal Complaints Committee (ICC) handles all complaints confidentially and independently. "
                "Any employee may raise a complaint in writing within three months of an incident via icc@elevate.local."
            ),
            "question": "Which body handles POSH complaints confidentially at AV Elevate?",
            "options": [
                "The Internal Complaints Committee (ICC)",
                "The IT Helpdesk",
                "The Finance Audit Team",
            ],
            "answer": 0,
        },
        {
            "title": "Day 1 Joining Essentials & Benefits Guide",
            "category": "Joining Resources",
            "resource_type": "guide",
            "department_scope": None,
            "role_scope": None,
            "duration_minutes": 15,
            "is_mandatory": True,
            "summary": "Quick-start guide covering payroll dates, leave accrual, health insurance, and IT support.",
            "content": (
                "Salary is disbursed on the last working day of each month. Full-time employees receive 18 annual earned "
                "leaves, 10 sick leaves, and 10 public holidays. Health insurance covers the employee plus spouse/dependents "
                "from Day 1 upon submitting dependent details in the Document Centre. IT access tickets are resolved within "
                "one business day through #it-support."
            ),
            "question": "When is monthly salary disbursed at AV Elevate?",
            "options": [
                "The 15th of every month",
                "The last working day of each month",
                "Every two Fridays",
            ],
            "answer": 1,
        },
        {
            "title": "Information Security & Data Privacy Basics",
            "category": "Company Policies",
            "resource_type": "policy",
            "department_scope": None,
            "role_scope": None,
            "duration_minutes": 25,
            "is_mandatory": True,
            "summary": "Password hygiene, MFA requirements, handling customer PII, and incident reporting.",
            "content": (
                "Multi-factor authentication (MFA) is mandatory on email, source control, HRIS, and CRM platforms. "
                "Never paste customer personal data or API keys into public chatbots or unapproved tools. "
                "Suspected phishing emails or device loss must be reported to Security within 2 hours so sessions "
                "can be revoked safely."
            ),
            "question": "How quickly should you report a suspected phishing email or lost laptop to Security?",
            "options": [
                "Within 2 hours",
                "At the next quarterly review",
                "Only after a breach is confirmed",
            ],
            "answer": 0,
        },
        {
            "title": "Engineering Architecture & PR Standards",
            "category": "Department Learning",
            "resource_type": "training",
            "department_scope": "Technology",
            "role_scope": "Software Engineer",
            "duration_minutes": 45,
            "is_mandatory": False,
            "summary": "Service boundaries, pull request checklist, automated testing expectations, and incident playbooks.",
            "content": (
                "Every pull request requires at least one peer approval, passing unit/integration checks, and clear "
                "rollback notes for schema changes. Production deployments follow canary rollout for core services. "
                "Engineers pair with their buddy on their first three production PRs to absorb codebase conventions."
            ),
            "question": "What is required before merging a pull request into the main branch?",
            "options": [
                "Only a commit message starting with fix:",
                "At least one peer approval and passing automated checks",
                "Verbal approval in a daily stand-up",
            ],
            "answer": 1,
        },
        {
            "title": "Product Discovery & Cross-Functional Rituals",
            "category": "Role Learning",
            "resource_type": "training",
            "department_scope": "Technology",
            "role_scope": "Product Engineer",
            "duration_minutes": 30,
            "is_mandatory": False,
            "summary": "How Product, Design, and Engineering align on PRDs, customer feedback loops, and sprint outcomes.",
            "content": (
                "Product Engineers participate directly in weekly discovery calls alongside PMs and Designers. "
                "Feature specs document the customer problem, success metric, edge cases, and instrumentation plan "
                "before implementation begins. Post-launch reviews run 14 days after release."
            ),
            "question": "When do post-launch reviews run after a feature release?",
            "options": [
                "14 days after release",
                "1 year after release",
                "Only when a customer complains",
            ],
            "answer": 0,
        },
        {
            "title": "Structured Talent Acquisition Playbook",
            "category": "Role Learning",
            "resource_type": "training",
            "department_scope": "HR",
            "role_scope": "Talent Acquisition Associate",
            "duration_minutes": 35,
            "is_mandatory": False,
            "summary": "Competency scorecards, bias-free interviewing, candidate SLA standards, and offer governance.",
            "content": (
                "Every open role requires a calibrated hiring scorecard before sourcing starts. Recruiters respond "
                "to active candidates within 48 business hours and collect structured interviewer feedback inside the "
                "ATS within 24 hours of each interview stage."
            ),
            "question": "Within how many hours should interviewers submit structured ATS feedback?",
            "options": [
                "24 hours",
                "7 days",
                "At the end of the quarter",
            ],
            "answer": 0,
        },
        {
            "title": "People Operations & Policy Administration Guide",
            "category": "Department Learning",
            "resource_type": "training",
            "department_scope": "HR",
            "role_scope": "People Operations Associate",
            "duration_minutes": 40,
            "is_mandatory": False,
            "summary": "End-to-end onboarding checklist governance, employee documentation compliance, and SLA handling.",
            "content": (
                "People Operations manages the Pre-Joining to Day 90 lifecycle: document verification, statutory "
                "compliance tracking (including POSH), buddy assignment audits, and confidential survey operations. "
                "Employee documents must remain encrypted and accessible strictly on a need-to-know basis."
            ),
            "question": "Who should have access to an employee's submitted personal documents?",
            "options": [
                "All peers in the same department",
                "The employee and authorised HR personnel on a need-to-know basis",
                "Anyone with the shared drive link",
            ],
            "answer": 1,
        },
        {
            "title": "Customer Success Lifecycle & Product Mastery",
            "category": "Role Learning",
            "resource_type": "training",
            "department_scope": "Customer Success",
            "role_scope": "Customer Success Associate",
            "duration_minutes": 45,
            "is_mandatory": False,
            "summary": "Onboarding kickoff playbooks, health scoring, renewal signals, and escalation coordination.",
            "content": (
                "Customer Success partners guide accounts from kickoff to value realisation within 60 days. "
                "Key health indicators include weekly active usage, open support ticket age, and executive sponsor "
                "engagement. Risks flagged as amber trigger a joint recovery plan with Product and Support."
            ),
            "question": "What triggers a joint recovery plan for a customer account?",
            "options": [
                "Health indicator flagged as amber/at-risk",
                "A single feature request email",
                "Routine monthly invoice issuance",
            ],
            "answer": 0,
        },
    ]

    for item in resources:
        existing = db.scalar(
            select(PolicyResource).where(PolicyResource.title == item["title"])
        )
        if not existing:
            db.add(
                PolicyResource(
                    title=item["title"],
                    category=item["category"],
                    resource_type=item["resource_type"],
                    department_scope=item["department_scope"],
                    role_scope=item["role_scope"],
                    duration_minutes=item["duration_minutes"],
                    is_mandatory=item["is_mandatory"],
                    summary=item["summary"],
                    content=item["content"],
                    source_path=f"knowledge_base/{item['category'].lower().replace(' ', '_')}",
                    knowledge_check_question=item["question"],
                    knowledge_check_options=json.dumps(item["options"]),
                    knowledge_check_answer=item["answer"],
                    is_approved=True,
                    rag_indexed=False,
                )
            )
    db.flush()


def _seed_announcements(db) -> None:
    items = [
        (
            "Welcome to Q4 Onboarding Cohort",
            "All new joiners are invited to the monthly cross-functional welcome mixer this Friday at 4:00 PM IST.",
            None,
            "event",
        ),
        (
            "Mandatory Compliance Reminder",
            "Please ensure POSH awareness training and Information Security basics are completed within your first 30 days.",
            None,
            "compliance",
        ),
        (
            "Engineering Demo Day",
            "Join the Technology team every alternate Thursday to demo shipped milestones and learn platform architecture.",
            "Technology",
            "department",
        ),
        (
            "People Ops Office Hours",
            "Drop into HR office hours every Wednesday (2:00–3:00 PM IST) for benefits, payroll, or policy questions.",
            "HR",
            "department",
        ),
        (
            "Customer Voice Roundtable",
            "Customer Success reviews real customer stories every Tuesday to share product insights across teams.",
            "Customer Success",
            "department",
        ),
    ]
    for title, body, dept_scope, category in items:
        existing = db.scalar(
            select(OnboardingAnnouncement).where(OnboardingAnnouncement.title == title)
        )
        if not existing:
            db.add(
                OnboardingAnnouncement(
                    title=title,
                    body=body,
                    department_scope=dept_scope,
                    category=category,
                )
            )
    db.flush()


def _seed_employee_details(db, profile: OnboardingProfile, buddies: dict[str, User]) -> None:
    emp = profile.employee
    name = emp.full_name
    start_dt = profile.start_date
    today = date.today()

    # Buddy assignment
    buddy_name = BUDDY_MAP.get(name)
    if buddy_name and not profile.buddy_id:
        profile.buddy_id = buddies[buddy_name].id

    # Tasks (only seed if empty so user edits are NEVER overwritten on re-seed!)
    existing_tasks = db.scalars(
        select(OnboardingTask).where(OnboardingTask.profile_id == profile.id)
    ).all()
    if not existing_tasks:
        custom = ROLE_CUSTOM_TITLES.get(name, {})
        state_cfg = EMPLOYEE_TASK_STATES.get(name, {"completed": set(), "in_progress": set()})
        created_tasks: list[OnboardingTask] = []

        for idx, (phase, title, desc, cat, owner_type, editable, offset_days, why, dep_idx) in enumerate(
            BASE_TASK_BLUEPRINT
        ):
            final_title = custom.get(title, title)
            if idx in state_cfg["completed"]:
                status = TaskStatus.COMPLETED
                completed_at = _utcnow() - timedelta(days=max(1, (today - (start_dt + timedelta(days=offset_days))).days))
            elif idx in state_cfg["in_progress"]:
                status = TaskStatus.IN_PROGRESS
                completed_at = None
            else:
                status = TaskStatus.PENDING
                completed_at = None

            responsible_id = emp.id
            if owner_type == OwnerType.MANAGER and profile.manager_id:
                responsible_id = profile.manager_id
            elif owner_type == OwnerType.HR:
                hr_lead = db.scalar(select(User).where(User.email == "ananya.sharma@elevate.local"))
                responsible_id = hr_lead.id if hr_lead else None

            dep_id = created_tasks[dep_idx].id if dep_idx is not None else None
            task = OnboardingTask(
                profile_id=profile.id,
                title=final_title,
                description=desc,
                phase=phase,
                category=cat,
                status=status,
                owner_type=owner_type,
                responsible_user_id=responsible_id,
                is_mandatory=True,
                employee_editable=editable,
                why_it_matters=why,
                depends_on_task_id=dep_id,
                sort_order=idx,
                due_date=start_dt + timedelta(days=offset_days),
                completed_at=completed_at,
            )
            db.add(task)
            db.flush()
            created_tasks.append(task)

        # Keep profile progress strictly derived from real DB tasks
        completed_count = sum(1 for t in created_tasks if t.status == TaskStatus.COMPLETED)
        profile.progress_percent = round((completed_count / len(created_tasks)) * 100)

    # Milestones (including Go-live readiness)
    existing_ms = db.scalars(
        select(Milestone).where(Milestone.profile_id == profile.id)
    ).all()
    if not existing_ms:
        ms_specs = [
            ("Pre-Joining Readiness", OnboardingPhase.PRE_JOINING, 0),
            ("Day 15 Orientation Check-in", OnboardingPhase.DAY_1_30, 15),
            ("Go-live Readiness & Day 30 Review", OnboardingPhase.DAY_1_30, 30),
            ("Day 60 Role Alignment", OnboardingPhase.DAY_30_90, 60),
            ("90-Day Milestone Review", OnboardingPhase.DAY_30_90, 90),
        ]
        for title, phase, target_day in ms_specs:
            ms_status = TaskStatus.COMPLETED if (today - start_dt).days > target_day + 2 and profile.progress_percent >= 60 else (
                TaskStatus.IN_PROGRESS if abs((today - start_dt).days - target_day) <= 10 else TaskStatus.PENDING
            )
            if name == "Rohan Gupta" and target_day <= 60:
                ms_status = TaskStatus.COMPLETED
            elif name == "Aarav Mehta" and target_day <= 30:
                ms_status = TaskStatus.COMPLETED
            elif name == "Sneha Iyer" and target_day == 0:
                ms_status = TaskStatus.COMPLETED
            db.add(
                Milestone(
                    profile_id=profile.id,
                    title=title,
                    phase=phase,
                    target_day=target_day,
                    due_date=start_dt + timedelta(days=target_day),
                    status=ms_status,
                    completed_at=_utcnow() if ms_status == TaskStatus.COMPLETED else None,
                )
            )

    # Required Joining Documents
    existing_docs = db.scalars(
        select(OnboardingDocument).where(OnboardingDocument.profile_id == profile.id)
    ).all()
    if not existing_docs:
        docs_spec = [
            ("Signed Offer Letter", "offer", "Counter-signed employment offer letter confirming role and joining date.", DocumentStatus.VERIFIED),
            ("Government Photo ID (Passport / Aadhaar)", "identity", "Valid government-issued photo identification for verification.", DocumentStatus.VERIFIED if profile.progress_percent >= 45 else DocumentStatus.SUBMITTED),
            ("Tax & Payroll Declaration (PAN / Form)", "tax", "PAN card copy and bank details required for monthly salary processing.", DocumentStatus.VERIFIED if profile.progress_percent >= 60 else DocumentStatus.PENDING),
            ("Signed NDA & Code of Conduct", "compliance", "Confidentiality agreement and acceptable use acknowledgement.", DocumentStatus.VERIFIED if profile.progress_percent >= 75 else DocumentStatus.PENDING),
            ("Previous Employment / Experience Letter", "employment", "Relieving or experience letter from prior employer (if applicable).", DocumentStatus.SUBMITTED if profile.progress_percent >= 90 else DocumentStatus.PENDING),
        ]
        for title, doc_type, desc, st in docs_spec:
            db.add(
                OnboardingDocument(
                    profile_id=profile.id,
                    title=title,
                    doc_type=doc_type,
                    description=desc,
                    is_required=True,
                    status=st,
                    submitted_at=_utcnow() if st != DocumentStatus.PENDING else None,
                )
            )

    # Role-shadowing contacts
    existing_shadow = db.scalars(
        select(ShadowingSession).where(ShadowingSession.profile_id == profile.id)
    ).all()
    if not existing_shadow:
        shadow_specs = {
            "Aarav Mehta": [("Siddharth Joshi", "Production deployment & monitoring walkthrough", TaskStatus.COMPLETED), ("Divya Menon", "Architecture RFC review session", TaskStatus.PENDING)],
            "Priya Nair": [("Divya Menon", "Product discovery & PRD review shadowing", TaskStatus.IN_PROGRESS), ("Tanvi Deshmukh", "Customer feedback triage call", TaskStatus.PENDING)],
            "Rohan Gupta": [("Kunal Bansal", "Offer calibration & stakeholder debrief", TaskStatus.COMPLETED), ("Ananya Sharma", "Quarterly workforce planning preview", TaskStatus.COMPLETED)],
            "Sneha Iyer": [("Kunal Bansal", "Employee onboarding ops queue shadowing", TaskStatus.PENDING), ("Ananya Sharma", "Policy exception handling walkthrough", TaskStatus.PENDING)],
            "Kabir Malhotra": [("Tanvi Deshmukh", "Enterprise account QBR shadowing", TaskStatus.COMPLETED), ("Neha Kapoor", "Product roadmap briefing for CS", TaskStatus.PENDING)],
        }
        for idx, (mentor, topic, st) in enumerate(shadow_specs.get(name, [])):
            db.add(
                ShadowingSession(
                    profile_id=profile.id,
                    mentor_name=mentor,
                    topic=topic,
                    scheduled_date=today + timedelta(days=3 + idx * 5),
                    status=st,
                )
            )

    # Introduction requests
    existing_intros = db.scalars(
        select(IntroductionRequest).where(IntroductionRequest.profile_id == profile.id)
    ).all()
    if not existing_intros and profile.buddy:
        db.add(
            IntroductionRequest(
                profile_id=profile.id,
                contact_name=profile.buddy.full_name,
                contact_role=profile.buddy.designation,
                contact_email=profile.buddy.email,
                relation_type="buddy",
                preferred_date=start_dt + timedelta(days=2),
                note="Initial welcome coffee chat and team tips.",
                status="completed" if profile.progress_percent >= 45 else "scheduled",
            )
        )

    # Role-specific Development Goals
    existing_goals = db.scalars(
        select(Goal).where(Goal.profile_id == profile.id)
    ).all()
    if not existing_goals:
        goals_map = {
            "Aarav Mehta": [
                ("role_expectation", "Ship first two scoped backend/frontend PRs with clean test coverage", OnboardingPhase.DAY_1_30, 100, TaskStatus.COMPLETED, "Completed both PRs and resolved peer review comments quickly."),
                ("personal_goal", "Deepen distributed systems & API performance skills", OnboardingPhase.DAY_30_90, 60, TaskStatus.IN_PROGRESS, "Reviewing caching patterns and database query plans."),
                ("competency", "Software engineering reliability & technical communication", OnboardingPhase.DAY_30_90, 50, TaskStatus.IN_PROGRESS, "Waiting on manager feedback from Rahul to calibrate focus areas."),
                ("skill", "Automated testing & observability instrumentation", OnboardingPhase.DAY_30_90, 40, TaskStatus.IN_PROGRESS, ""),
            ],
            "Priya Nair": [
                ("role_expectation", "Contribute independently to one sprint feature discovery-to-ship cycle", OnboardingPhase.DAY_30_90, 45, TaskStatus.IN_PROGRESS, "Shadowing sprint planning and customer calls with Ananya."),
                ("personal_goal", "Strengthen product understanding across core onboarding workflows", OnboardingPhase.DAY_1_30, 55, TaskStatus.IN_PROGRESS, ""),
                ("competency", "Cross-functional collaboration with Design, PM & CS", OnboardingPhase.DAY_30_90, 40, TaskStatus.IN_PROGRESS, ""),
                ("skill", "Feature instrumentation & product analytics interpretation", OnboardingPhase.DAY_30_90, 25, TaskStatus.PENDING, ""),
            ],
            "Rohan Gupta": [
                ("role_expectation", "Own end-to-end screening pipeline for 3 open requisitions", OnboardingPhase.DAY_30_90, 95, TaskStatus.IN_PROGRESS, "Pipeline SLA consistently under 48 hours."),
                ("personal_goal", "Master structured recruitment processes and debrief facilitation", OnboardingPhase.DAY_1_30, 100, TaskStatus.COMPLETED, "Completed shadowing and calibrated scorecards with hiring leads."),
                ("competency", "Hiring manager stakeholder management", OnboardingPhase.DAY_30_90, 85, TaskStatus.IN_PROGRESS, "Preparing summary for 90-day milestone review."),
                ("skill", "Talent analytics & funnel conversion reporting", OnboardingPhase.DAY_30_90, 75, TaskStatus.IN_PROGRESS, ""),
            ],
            "Sneha Iyer": [
                ("role_expectation", "Process onboarding checklists and compliance trackers with zero missed SLAs", OnboardingPhase.DAY_1_30, 40, TaskStatus.IN_PROGRESS, ""),
                ("personal_goal", "Build fluency in people operations workflows & HRIS hygiene", OnboardingPhase.DAY_1_30, 35, TaskStatus.IN_PROGRESS, ""),
                ("competency", "Company policy understanding (POSH, Leave, Data Privacy)", OnboardingPhase.DAY_1_30, 20, TaskStatus.PENDING, "Need to prioritize POSH training module this week."),
                ("skill", "Confidential employee communication & documentation audits", OnboardingPhase.DAY_30_90, 20, TaskStatus.PENDING, ""),
            ],
            "Kabir Malhotra": [
                ("role_expectation", "Lead onboarding kickoff check-ins for 5 new customer accounts", OnboardingPhase.DAY_30_90, 65, TaskStatus.IN_PROGRESS, ""),
                ("personal_goal", "Complete product mastery certification & customer health playbook", OnboardingPhase.DAY_1_30, 100, TaskStatus.COMPLETED, "Certification completed; applying health scoring in shadowing calls."),
                ("competency", "Customer understanding & proactive renewal storytelling", OnboardingPhase.DAY_30_90, 55, TaskStatus.IN_PROGRESS, ""),
                ("skill", "Functional business overview & cross-team escalation mapping", OnboardingPhase.DAY_30_90, 30, TaskStatus.PENDING, ""),
            ],
        }
        for gtype, title, phase, pct, st, reflection in goals_map.get(name, []):
            db.add(
                Goal(
                    profile_id=profile.id,
                    title=title,
                    description=f"Role-aligned {gtype.replace('_', ' ')} for {emp.designation}.",
                    goal_type=gtype,
                    phase=phase,
                    created_by_id=profile.manager_id,
                    status=st,
                    target_date=start_dt + timedelta(days=30 if phase == OnboardingPhase.DAY_1_30 else 90),
                    progress_percent=pct,
                    self_reflection=reflection or None,
                    employee_editable=True,
                )
            )

    # Seed realistic initial learning progress (without auto-completing unopened courses)
    all_resources = db.scalars(select(PolicyResource)).all()
    for res in all_resources:
        existing_lp = db.scalar(
            select(LearningProgress).where(
                LearningProgress.user_id == emp.id,
                LearningProgress.resource_id == res.id,
            )
        )
        if existing_lp:
            continue
        status = "not_started"
        passed = False
        completed_at = None
        if res.title == "Day 1 Joining Essentials & Benefits Guide":
            status, passed, completed_at = "completed", True, _utcnow() - timedelta(days=10)
        elif res.title == "POSH Awareness & Respectful Workplace" and name != "Sneha Iyer":
            status, passed, completed_at = "completed", True, _utcnow() - timedelta(days=8)
        elif res.title == "Code of Conduct & Workplace Ethics" and profile.progress_percent >= 60:
            status, passed, completed_at = "completed", True, _utcnow() - timedelta(days=7)
        elif res.title == "Engineering Architecture & PR Standards" and name == "Aarav Mehta":
            status, passed, completed_at = "completed", True, _utcnow() - timedelta(days=5)
        elif res.title == "Product Discovery & Cross-Functional Rituals" and name == "Priya Nair":
            status = "in_progress"
        elif res.title == "Customer Success Lifecycle & Product Mastery" and name == "Kabir Malhotra":
            status, passed, completed_at = "completed", True, _utcnow() - timedelta(days=4)

        db.add(
            LearningProgress(
                user_id=emp.id,
                resource_id=res.id,
                status=status,
                opened_at=_utcnow() - timedelta(days=5) if status != "not_started" else None,
                knowledge_check_passed=passed,
                completed_at=completed_at,
            )
        )


def seed_phase2() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_additive_columns(engine)
    seed_phase1()

    db = SessionLocal()
    try:
        departments = {d.name: d for d in db.scalars(select(Department)).all()}
        buddies = _ensure_buddies(db, departments)
        _seed_learning_resources(db)
        _seed_announcements(db)

        profiles = db.scalars(select(OnboardingProfile)).all()
        for profile in profiles:
            _seed_employee_details(db, profile, buddies)

        db.commit()
        print("AV Elevate Phase 2 seed completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_phase2()
