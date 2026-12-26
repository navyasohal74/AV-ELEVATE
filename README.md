# AV Elevate — by AceVector

**Intelligent Onboarding. Meaningful Growth.**

AV Elevate is AceVector's AI-powered employee onboarding and experience intelligence platform covering the complete 90-day onboarding journey (`Pre-Joining`, `Day 1–30`, and `Day 30–90`). Instead of acting as a static HR checklist or generic chatbot, it unifies HR-driven invite-only employee lifecycle management, live database workflows, explainable friction detection, human-in-the-loop agentic interventions, privacy-preserving organisational memory, and role-scoped Gemini + FAISS RAG copilots.

---

## Problem Statement

Conventional onboarding tools scatter tasks across spreadsheets, emails, and policy PDFs while reminding the wrong person (for example, nagging a new joiner when manager feedback is the actual blocker). HR lacks live visibility into recurring bottlenecks without compromising individual feedback confidentiality.

## Product Philosophy

- **Shared source of truth:** Employee, Hiring Manager, and HR dashboards operate on the same live SQLite database.
- **Correct owner attribution:** Reminders target the actual owner of a blocker (employee, hiring manager, or HR).
- **Human-in-the-loop AI:** Gemini synthesises evidence and recommends actions, but never invents facts, never executes arbitrary code/SQL, and never triggers consequential actions without explicit human approval.
- **Privacy by design:** Confidential feedback is masked and small cohorts (`n < 2`) are suppressed in organisation-wide summaries.
- **Zero fabricated analytics:** Historical trend series remain intentionally empty until multi-period snapshots exist.

---

## Main Features

### 1. New Joiner (Employee) Dashboard (`/employee`)
- Personalised welcome, overall progress, current phase, next milestone, announcements, and rule-based recommendations.
- Interactive 90-day journey (`Pre-Joining`, `Day 1–30`, `Day 30–90`) with task statuses, dependencies, deadlines, owners, and completion dates.
- Learning & Knowledge Centre with search, categories, filters, mandatory tracking, and knowledge checks (opening does not auto-complete).
- Document Centre with real FastAPI upload/download, extension + magic-byte validation, size caps, and UUID storage filenames.
- People Connections (manager, buddy, team directory, role shadowing, and introduction requests).
- Confidential Feedback & 30/90-day Experience Surveys.
- Development Goals, self-reflections, and discussion prep.
- Notification Centre (employee-owned alerts only), Support Actions (approved/executed support updates without internal hypotheses), and Employee AI Copilot.

### 2. Hiring Manager Dashboard (`/manager`)
- Live overview of assigned direct reports only (`Rahul Verma`, `Neha Kapoor`, `Ananya Sharma`, `Vikram Singh`).
- Individual journey inspection, manager-owned task updates (cross-dashboard synced), goal setting, buddy coordination, role shadowing, and manager observations.
- Smart Nudges with rule ID, severity, owner attribution, evidence, acknowledge/resolve actions, and audit logs.
- Intervention Approval Centre (propose from nudge with Gemini recommendation, approve, reject with required reason, request changes, idempotent execute, and immutable audit history).
- Manager AI Copilot strictly scoped to assigned team members.

### 3. HR Intelligence Dashboard (`/hr`)
- Organisation-wide overview, searchable/sortable employee directory, and read-only journey inspection.
- **Employee Management (`/hr/management`):** Invite-only employee directory (active/archived filters, activation status, joining date), Add Employee form (configurable `ALLOWED_WORK_EMAIL_DOMAINS`, auto-generates 20 tasks across 3 phases, 5 milestones, 5 document slots, learning assignments, buddy intro, and Smart Nudges), Employee Details (edit permitted fields, reissue one-time invite, safe archive/restore with session revocation, and permanent delete eligibility checks). No public signup exists.
- People Analytics (Recharts) for department completion, phase completion, task status distribution, and employee progress comparison.
- Onboarding Health monitoring with transparent rule-based evidence and confidential feedback summaries (`n < 2` department suppression).
- Friction & Nudges management, manual evaluation trigger, scheduler controls, and severity/blocker breakdowns.
- Interventions governance, approval queue, and outcome metrics (with explicit correlation vs. causation note).
- Onboarding Memory dashboard aggregating recurring patterns with cohort suppression and verified vs. emerging vs. AI recommendation labels.
- HR AI Copilot backed by live org analytics, anonymised memory, and RAG policies.

---

## Architecture & Core Intelligence Engines

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/API.md](docs/API.md) for system diagrams, API endpoints, and module maps.

1. **Authentication & Strict RBAC** — Argon2id password hashing + HS256 JWT (`PyJWT`), `/api/v1/auth/{login,me,logout}`, and server-side ownership checks on every endpoint.
2. **Gemini API + FAISS RAG Copilot** — Official `google-genai` SDK (`gemini-3.1-flash-lite` chat + `gemini-embedding-001` 3072-dim embeddings) paired with local `faiss-cpu` vector search over 7 markdown knowledge base documents (`16` approved DB/KB docs indexed without duplicates into `backend/vector_store/`).
3. **Smart Nudges & Friction Detection** — 17-rule deterministic engine with lifecycle (`DETECTED -> ACTIVE -> ACKNOWLEDGED -> IN_PROGRESS -> RESOLVED` plus `ESCALATED` and `DISMISSED`), deduplication, auto-resolution, `nudge_audit_logs`, and a controlled single-instance in-process scheduler.
4. **Agentic Intervention Engine** — `DETECT -> INVESTIGATE -> IDENTIFY OWNER -> GENERATE RECOMMENDATION -> HUMAN APPROVAL -> SAFE EXECUTION -> TRACK OUTCOME -> RESOLVE` with idempotent allow-listed execution (`409` on duplicate execute) and `intervention_audit_logs`.
5. **Onboarding Memory** — Aggregates recurring blockers, training delays, shadowing progress, intervention outcomes, and anonymised feedback with `MIN_COHORT_SIZE = 2`.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, Vite 6, JavaScript, Tailwind CSS v4, React Router v7, Recharts 2.15, Lucide React |
| Backend | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| Database | SQLite (dev) / PostgreSQL (prod reference via `docker-compose.yml`) + SQLAlchemy 2.x (`24` tables, additive idempotent migrations) |
| Auth | Argon2id (`argon2-cffi`), JWT HS256 (`PyJWT`) |
| AI & RAG | Google Gemini API (`google-genai`), FAISS (`faiss-cpu`), NumPy |

---

## Database Overview

`backend/nexora90.db` contains **24 SQLAlchemy tables** across five domains:
- **Organisation:** `departments`, `users`, `onboarding_profiles`
- **Onboarding:** `onboarding_tasks`, `milestones`, `onboarding_documents`, `goals`, `shadowing_sessions`, `introduction_requests`, `onboarding_announcements`
- **Knowledge & Feedback:** `policy_resources`, `learning_progress`, `feedback_surveys`, `performance_reviews`
- **Intelligence & Audit:** `smart_nudges`, `nudge_audit_logs`, `interventions`, `intervention_audit_logs`, `onboarding_memory_themes`, `copilot_conversations`, `copilot_messages`
- **Lifecycle & Security:** `activation_tokens`, `password_reset_tokens`, `security_audit_logs` *(live table count reported via `GET /api/v1/health`)*

Additive schema upgrades are applied automatically on startup via `backend/app/db/migrations.py` (`ensure_additive_columns`), preserving existing records.

---

## Privacy & Security Safeguards

See [docs/SECURITY.md](docs/SECURITY.md) for the full threat model and security audit notes. Highlights:
- Server-derived JWT identity only (client-supplied roles/user IDs are ignored or rejected).
- Dual-layer RBAC (`assert_self_employee`, `assert_self_manager`, `require_manager_access`, `require_hr`) including legacy endpoints delegated through Phase 6/7 safety engines.
- File upload allow-list, size limit, UUID filenames, magic-byte validation, `Path.is_relative_to()` traversal guard, and `attachment` downloads.
- Prompt-injection XML tag isolation + regex guardrails; retrieved KB chunks treated strictly as untrusted data.
- Small-cohort suppression (`MIN_COHORT_SIZE = 2`) in both Onboarding Memory and HR feedback summaries.

---

## Quick Start (Local Development)

### Prerequisites
- Python **3.12**
- Node.js **20+** / npm **10+**

### 1. Backend Setup (PowerShell)
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `backend/.env` locally (never commit it) and set:
- `SECRET_KEY` (generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"`)
- `GEMINI_API_KEY` (required only for live Gemini chat/embedding features)

### 2. Initialise Database & Provision Demo Accounts
```powershell
# Idempotent Phase 1 -> 2 -> 3 seed (5 joiners, 4 managers/HR, 100 tasks, resources, nudges)
.\.venv\Scripts\python.exe -m app.db.seed_phase3

# Provision local Argon2id demo passwords (prompts securely if DEMO_PASSWORD env var is unset)
.\.venv\Scripts\python.exe -m app.db.provision_demo_users
```

### 3. Start Backend Server
```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8008
```
Health check: `http://127.0.0.1:8008/api/v1/health`

### 4. Frontend Setup & Startup
```powershell
cd ..\frontend
npm install
npm run dev
```
Open `http://localhost:5173/login`. See [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for the three-persona walkthrough.

### 5. Environment Variables
All variables are templated in [`backend/.env.example`](backend/.env.example):
- `APP_NAME`, `APP_ENV`, `DEBUG`, `API_V1_PREFIX`
- `DATABASE_URL`, `CORS_ORIGINS`
- `SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`
- `DEMO_PASSWORD` *(CLI provisioning only — never used by the API)*
- `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL` (`gemini-3.1-flash-lite`), `GEMINI_EMBEDDING_MODEL` (`gemini-embedding-001`), `GEMINI_TIMEOUT_SECONDS`
- `KNOWLEDGE_BASE_DIR`, `VECTOR_INDEX_DIR`
- `NUDGE_EVALUATOR_ENABLED`, `NUDGE_EVALUATOR_INTERVAL_SECONDS`
- `FRONTEND_BASE_URL`, `ACTIVATION_TOKEN_EXPIRE_HOURS`, `PASSWORD_RESET_EXPIRE_MINUTES`
- `ALLOWED_WORK_EMAIL_DOMAINS` *(comma-separated approved domains; `.local` and personal domains are blocked in production unless explicitly listed)*
- `RATE_LIMIT_ENABLED`, `AUTH_RATE_LIMIT_PER_MINUTE`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_TLS`, `SMTP_TIMEOUT_SECONDS`, `SMTP_MAX_RETRIES` *(optional — reports `SENT` only when SMTP accepts delivery, `NOT_CONFIGURED` or `FAILED` otherwise; dev-only one-time activation link is never exposed in production)*

Frontend optionally accepts `VITE_API_BASE_URL` (defaults to `/api/v1` proxied by Vite). Never place secrets in frontend env vars.

---

## Running Tests & Production Build

Set `DEMO_PASSWORD` in your shell to match the password you provisioned locally:
```powershell
$env:DEMO_PASSWORD = "<your-local-dev-password>"
.\backend\.venv\Scripts\python.exe backend\tests\test_auth_rbac.py
.\backend\.venv\Scripts\python.exe backend\tests\test_av_elevate_lifecycle.py
.\backend\.venv\Scripts\python.exe backend\tests\test_email_and_delete.py
.\backend\.venv\Scripts\python.exe backend\tests\test_identity_migration_and_security.py
.\backend\.venv\Scripts\python.exe backend\tests\test_phase5_copilot.py
.\backend\.venv\Scripts\python.exe backend\tests\test_phase6_nudges.py
.\backend\.venv\Scripts\python.exe backend\tests\test_phase7_interventions_memory.py
.\backend\.venv\Scripts\python.exe backend\tests\test_phase8_qa.py
```
Frontend build:
```powershell
npm --prefix frontend run build
```

---

## Known Limitations & Production Roadmap

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full details. Key items remaining before hardened production deployment:
1. Migrate browser token storage from `sessionStorage` to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF protection.
2. Add refresh tokens and Redis-backed distributed rate limiting/revocation when scaling across multiple workers. *(Single-worker server-side JWT revocation via `users.token_version` and logout is already implemented.)*
3. Replace the single-instance in-process `NudgeScheduler` with an external worker/cron when scaling past 1 API worker.
4. Move from SQLite to managed PostgreSQL and configure persistent object storage + backups for `uploads/` and `vector_store/`.
5. Enforce HTTPS termination, secret manager rotation, and structured monitoring/rate limiting at the API gateway.
