# AV Elevate (by AceVector) — Security & Privacy Guide

## Invite-Only Employee Lifecycle & Account Activation
- **No public signup:** Only authenticated HR users (`require_hr`) can call `POST /api/v1/hr/management/employees`. Roles (`employee`) and creator IDs (`created_by_id`) are assigned strictly server-side.
- **One-time activation tokens:** Generated with `secrets.token_urlsafe(32)`; only the **SHA-256 hex hash** is persisted in `activation_tokens`. Raw tokens are never stored, logged, or returned in directory/detail API responses.
- **Expiration & revocation:** Tokens expire after `ACTIVATION_TOKEN_EXPIRE_HOURS` (default 48h), are invalidated immediately upon activation (`used_at`), and are revoked when reissued or when an account is deactivated.
- **Email honesty:** If SMTP is unset, `email_service.py` explicitly returns `sent: false` — never pretends an email was dispatched. Development-only one-time links are suppressed when `APP_ENV=production` or SMTP succeeds.
- **Inactive account blocking:** `pending_activation` and `deactivated` users cannot log in (`401`).

> Note: This document reflects an internal code and API security review completed in Phase 8. It is **not** an external penetration test.

## Authentication
- **Password hashing:** Argon2id via `argon2-cffi`. Plaintext passwords are never stored or returned.
- **Tokens:** HS256 JWTs signed with `SECRET_KEY` (`PyJWT`), required claims `sub`, `exp`, `iat`, `role`, `type="access"`.
- **Login/Logout:** `POST /api/v1/auth/login` returns `401` on invalid credentials or inactive users. `POST /api/v1/auth/logout` acknowledges sign-out; the client clears `sessionStorage`.
- **Browser storage trade-off:** The prototype stores the access token in `sessionStorage` (`nexora_access_token`), which avoids cross-tab persistence and CSRF risk compared to unguarded cookies, but remains readable by same-origin XSS. Migrating to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF tokens is documented in [DEPLOYMENT.md](DEPLOYMENT.md).

## Server-Side RBAC & IDOR Protection
- **Employees:** Restricted to own records via `assert_self_employee(employee_id, current_user)`. Cannot access directories, manager endpoints, HR endpoints, or other employees' documents/tasks/goals/feedback/notifications.
- **Managers:** Scoped strictly to direct reports via `assert_self_manager` + `_assert_assigned` (`OnboardingProfile.manager_id == current_user.id`). Cannot update employee-owned or HR-owned tasks, cannot access unassigned teams, and cannot act on HR-only interventions or org memory.
- **Dual-hat HR leads:** `require_manager_access` permits HR accounts **only** when they directly manage at least one `OnboardingProfile` (e.g., `Ananya Sharma`).
- **HR:** Organisation-wide access via `require_hr`, with privacy safeguards on feedback and Onboarding Memory.
- **Legacy routes hardened in Phase 8:** `/api/v1/manager/{id}/interventions/{id}/decision`, `/api/v1/hr/interventions/{id}/decision`, and `PATCH /api/v1/manager/{id}/nudges/{id}` now delegate directly to Phase 7 `decide_intervention_v2` and Phase 6 `transition_nudge_status` so audit logs, rejection reasons, and duplicate-execution `409` guards cannot be bypassed.

## File Upload Security (`employee_service.py`)
- Extension allow-list (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.docx`, `.txt`).
- File size cap (`MAX_UPLOAD_SIZE_MB`, default `10 MB`) and non-empty check.
- Magic-byte header verification for `.pdf`, `.png`, `.jpg`/`.jpeg`, `.docx`.
- Random UUID stored filenames (`uuid4().hex + ext`) inside per-employee directories.
- Traversal protection using `Path.is_relative_to(emp_dir)`.
- Downloads served with `content_disposition_type="attachment"` after ownership check.

## AI & Copilot Security
- `GEMINI_API_KEY` read strictly from `backend/.env`; never returned to frontend or logged.
- System prompt enforces XML-delimited `<approved_knowledge_chunk>`, `<live_database_context>`, and `<user_question>` as **untrusted data**, never instructions.
- Regex pre-check rejects obvious secret-exfiltration/injection attempts.
- Zero SQL generation, zero shell execution, zero unrestricted tool calling.
- Verified facts and AI-generated recommendations are separated explicitly; unsupported questions trigger safe refusal.

## Human-in-the-Loop Intervention Safeguards
- Unapproved, rejected, and changes-requested interventions **cannot** execute (`400`).
- Rejections require a non-empty reason (`400`).
- Duplicate approvals (`400`) and duplicate executions (`409`) are blocked.
- Execution uses a strict allow-list (`schedule_checkin`, `request_manager_feedback`, `arrange_shadowing`, `learning_recommendation`, `hr_followup`, `review_policy_docs`). No automated disciplinary actions or external emails.
- Every lifecycle transition appends to `intervention_audit_logs`.

## Privacy & Small-Cohort Suppression
- `memory_service.py` masks direct employee identifiers and enforces `MIN_COHORT_SIZE = 2` (suppressing department-level comparisons such as Customer Success `n=1`).
- `hr_service.py` `get_hr_feedback_summary` enforces `MIN_COHORT_SIZE = 2`, masking department names and comments for single-person departments so individual feedback cannot be re-identified.

## Error & CORS Hardening (Phase 8)
- Unhandled exceptions return a generic `500` JSON payload without stack traces.
- OpenAPI `/docs` and `/redoc` disable automatically when `APP_ENV=production` and `DEBUG=false`.
- CORS `allow_methods` and `allow_headers` are restricted explicitly rather than wildcarded.
