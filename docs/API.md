# AV Elevate — API Reference

All endpoints are served under `/api/v1` (Swagger UI at `/docs` in development).

## Authentication & Token-Gated Activation (`/api/v1/auth`)
- `POST /api/v1/auth/login` — Authenticate with email & Argon2id-verified password; returns HS256 JWT. Rejects `pending_activation` and `deactivated` accounts (`401`).
- `GET /api/v1/auth/me` — Return authenticated user derived strictly from verified JWT.
- `POST /api/v1/auth/logout` — Acknowledge logout; client clears `sessionStorage`.
- `GET /api/v1/auth/activate/verify?token=...` — Validate a one-time HR-issued activation link (does not consume the token; no public signup).
- `POST /api/v1/auth/activate` — Consume a valid, unexpired, unused activation token, hash password with Argon2id, activate account, and revoke other unused tokens.

## HR Employee Lifecycle Management (`/api/v1/hr/management`)
*Strictly restricted to authenticated HR users (`require_hr`). Employees and Managers receive `403`.*
- `GET /api/v1/hr/management/meta` — Live departments, eligible reporting managers, onboarding buddies, and SMTP delivery status.
- `GET /api/v1/hr/management/employees` — Live employee directory with `search`, `department`, `phase`, and `account_status` filters.
- `POST /api/v1/hr/management/employees` — Transactional employee creation (`role=employee` enforced server-side): creates `User`, `OnboardingProfile`, 20 tasks across 3 phases (`BASE_TASK_BLUEPRINT`), 5 milestones, 5 required document slots, department-matched learning assignments, buddy intro request, Smart Nudge evaluation, and SHA-256-hashed one-time activation token.
- `GET /api/v1/hr/management/employees/{employee_id}` — Detailed profile, completed/pending tasks, milestones, and invite metadata (never exposes raw tokens or confidential feedback).
- `PATCH /api/v1/hr/management/employees/{employee_id}` — Edit permitted profile fields (`full_name`, `designation`, `department_id`, `start_date`, `manager_id`, `buddy_id`, `is_active`). Deactivation revokes unused tokens.
- `POST /api/v1/hr/management/employees/{employee_id}/activation-invite` — Revoke prior unused tokens and issue a fresh one-time activation link.

## Existing Platform Endpoints
- **System:** `GET /api/v1/health`
- **Employee (self-only):** `/api/v1/employee/{employee_id}/{profile,overview,phases,tasks,milestones,documents,resources,people,feedback,surveys,development,copilot/context}`
- **Manager (assigned direct reports only):** `/api/v1/manager/{manager_id}/{overview,employees,goals,buddy,shadowing,feedback,nudges,interventions}`
- **HR Intelligence (HR-only):** `/api/v1/hr/{overview,employees,analytics,health-indicators,feedback-summary,owners,interventions}`
- **Copilot (JWT + RBAC):** `/api/v1/copilot/{status,models,context,conversations/{id},chat,reindex}`
- **Smart Nudges (JWT + RBAC):** `/api/v1/nudges/{rules,employee,manager,hr/summary,hr/evaluate,hr/scheduler,{id}/audit}`
- **Agentic Interventions (JWT + RBAC):** `/api/v1/interventions/{employee,manager,hr/summary,propose,{id}/decision,{id}/audit}`
- **Onboarding Memory (JWT + RBAC):** `/api/v1/memory/{hr,hr/refresh,manager}`
