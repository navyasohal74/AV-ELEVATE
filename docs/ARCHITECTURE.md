# AV Elevate (by AceVector) — System Architecture

> Note: Internal database tables, Python package paths, and `/api/v1` prefixes remain stable for backwards compatibility.

## High-Level Architecture

```mermaid
flowchart LR
  UI["React 19 + Vite Frontend"] -->|Bearer JWT /api/v1| API["FastAPI Backend"]
  API --> AUTH["JWT + RBAC Deps (Argon2id / PyJWT)"]
  AUTH --> SVC["Domain Services"]
  SVC --> DB[("SQLite + SQLAlchemy (21 tables)")]
  SVC --> UP[("Local Upload Store")]
  SVC --> NUDGE["Smart Nudge Rule Engine (17 rules)"]
  SVC --> INT["Agentic Intervention Engine"]
  SVC --> MEM["Onboarding Memory (min cohort = 2)"]
  SVC --> COP["Copilot Orchestrator"]
  COP --> RAG["FAISS Vector Store (3072-dim)"]
  COP --> GEM["Google Gemini API (google-genai)"]
  INT --> GEM
  MEM --> GEM
  SCHED["In-Process NudgeScheduler"] --> NUDGE
```

## Module Map

### Backend (`backend/app/`)
- **`core/`** — `config.py` (Pydantic settings), `security.py` (Argon2id + HS256 JWT), `deps.py` (`get_current_user`, `require_hr`, `require_manager_access`, `assert_self_employee`, `assert_self_manager`).
- **`db/`** — `database.py` (SQLAlchemy engine with SQLite `PRAGMA foreign_keys=ON`), `migrations.py` (idempotent additive column upgrades), `seed*.py`, `provision_demo_users.py`.
- **`models/`** — `enums.py`, `organization.py`, `onboarding.py`, `knowledge.py`, `intelligence.py`.
- **`services/`** — `employee_service.py`, `manager_service.py`, `hr_service.py`, `gemini_service.py`, `rag_service.py`, `copilot_service.py`, `nudge_engine.py`, `nudge_scheduler.py`, `intervention_service.py`, `memory_service.py`.
- **`api/v1/`** — `health.py`, `auth.py`, `employee.py`, `manager.py`, `hr.py`, `copilot.py`, `nudges.py`, `interventions.py`, `memory.py`.

### Frontend (`frontend/src/`)
- **`context/RoleContext.jsx`** — Bootstraps `/health` and `/auth/me`, handles login/logout and `nexora:unauthorized` expiry events.
- **`services/`** — Centralised `apiClient.js` attaching Bearer JWT + domain service wrappers.
- **`components/`** — `auth/ProtectedRoute.jsx`, `copilot/CopilotWorkspace.jsx`, `layout/{AppShell,Sidebar,TopBar}.jsx`, `ui/*`.
- **`pages/`** — Route-lazy-loaded pages for `employee/`, `manager/`, `hr/`, `auth/LoginPage.jsx`, and `shared/NotFoundPage.jsx`.

## Data Consistency & Cross-Dashboard Sync

All three workspaces query the same SQLAlchemy models:
1. Manager completes a manager-owned task (`PATCH /api/v1/manager/{manager_id}/employees/{employee_id}/tasks/{task_id}`).
2. `employee_service.recalculate_profile_progress()` recalculates `progress_percent` and `manager_feedback_pending`.
3. `nudge_engine.evaluate_profile_nudges()` updates/auto-resolves active nudges for that profile in a single transaction with `nudge_audit_logs`.
4. Employee dashboard, Manager team overview, and HR analytics immediately reflect the updated database state.

## RAG Pipeline (`backend/app/services/rag_service.py`)
1. Loads markdown documents from `backend/knowledge_base/` and approved `PolicyResource` DB entries.
2. Chunks with heading/section metadata and content hashes (prevents duplicate chunks on re-index).
3. Embeds via `gemini-embedding-001` (3072-dim normalized vectors).
4. Indexes into local `faiss-cpu` `IndexFlatIP` persisted under gitignored `backend/vector_store/`.
5. Filters retrieval by department scope and returns structured citations `[Document Name — Section]`.
