# AV Elevate (by AceVector) — Deployment Guide & Production Readiness

### Account Activation & SMTP Configuration
| Variable | Production Recommendation |
| --- | --- |
| `FRONTEND_BASE_URL` | Exact HTTPS public frontend URL used in invitation links |
| `ALLOWED_WORK_EMAIL_DOMAINS` | Comma-separated verified corporate domains (e.g. `company.com,subsidiary.com`). Personal domains (`gmail.com`, `yahoo.com`, `outlook.com`, etc.) and `.local` addresses are rejected automatically in production unless explicitly listed. |
| `ACTIVATION_TOKEN_EXPIRE_HOURS` | `24–48` hours |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM_EMAIL` / `SMTP_USE_TLS` / `SMTP_TIMEOUT_SECONDS` / `SMTP_MAX_RETRIES` | Configure transactional SMTP provider (TLS enabled). In `APP_ENV=production`, raw development activation links are never returned in API responses. |

### Verifying Real SMTP Delivery
After configuring real `SMTP_*` values in `backend/.env` (or your secrets manager):
```powershell
cd backend
.\.venv\Scripts\python.exe -c "from app.services.email_service import send_activation_email; print(send_activation_email(recipient_email='you@your-verified-domain.com', recipient_name='SMTP Smoke Test', activation_url='https://example.invalid/activate-smoke-test', expires_hours=48))"
```
Expected result: `'status': 'SENT'`, `'sent': True`, and the branded HTML + plain-text email arrives in your inbox. If credentials or DNS/SPF/DKIM are wrong, the call honestly returns `'status': 'FAILED'` with the error type and attempt count.

## Deployment Status Summary
AV Elevate v1.0 is verified as a complete **local/prototype enterprise SaaS application**. It is **not** claimed to be fully production-hardened out of the box. Complete the checklist below before exposing it to real employees or public traffic.

---

## Required Production Configuration

### Environment Variables (`backend/.env` or Secret Manager)
| Variable | Production Recommendation |
| --- | --- |
| `APP_ENV` | `production` (disables FastAPI debug mode and OpenAPI `/docs` & `/redoc` when `DEBUG=false`) |
| `DEBUG` | `false` |
| `SECRET_KEY` | Cryptographically random 48+ byte secret stored in a secret manager (`secrets.token_urlsafe(48)`) |
| `DATABASE_URL` | External managed PostgreSQL URL (e.g. `postgresql+psycopg://...`) instead of local SQLite |
| `CORS_ORIGINS` | Exact HTTPS frontend origin(s), comma-separated (no `*` wildcards) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15–60` minutes |
| `UPLOAD_DIR` | Persistent volume or object storage (S3/GCS/Azure Blob) with encrypted backups |
| `MAX_UPLOAD_SIZE_MB` | `10` (also enforce matching reverse-proxy body limit) |
| `GEMINI_API_KEY` | Loaded from secret manager; rotate if ever exposed |
| `GEMINI_CHAT_MODEL` | `gemini-3.1-flash-lite` (verify availability for your Google Cloud/AI Studio project) |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` |
| `VECTOR_INDEX_DIR` | Persistent mounted volume; re-run `POST /api/v1/copilot/reindex` (HR-only) whenever policies change |
| `NUDGE_EVALUATOR_ENABLED` | `false` on web workers when running >1 worker; run an external cron/scheduler instead |

### Frontend Build
```powershell
cd frontend
npm ci
npm run build
```
Serve `frontend/dist/` behind HTTPS (Nginx, Caddy, Cloudflare Pages, or static CDN) and proxy `/api` to the FastAPI backend so origin/CORS stays tight.

### Health Check
Configure orchestrator readiness/liveness probes against:
```
GET /api/v1/health
```
Verifies API availability, database connectivity (`SELECT 1`), and schema table count.

---

## Remaining Production Hardening Requirements (Honest Checklist)

1. **Cookie-based Auth & CSRF:** Migrate frontend token storage from `sessionStorage` to `HttpOnly; Secure; SameSite=Lax` cookies with anti-CSRF tokens to defend against XSS token theft.
2. **Refresh Tokens & Revocation:** Implement short-lived access tokens + rotating refresh tokens and server-side revocation (Redis/DB token version check) so logout/deactivation invalidates existing tokens immediately.
3. **Multi-Worker Nudge Scheduler:** `NudgeScheduler` currently runs in-process inside FastAPI lifespan with an `asyncio.Lock`. For multi-worker or multi-replica deployments, set `NUDGE_EVALUATOR_ENABLED=false` on API replicas and run a single dedicated cron job / worker process invoking `evaluate_all_nudges`.
4. **Database Migration Tooling:** Migrate from SQLite + `ensure_additive_columns` to PostgreSQL + Alembic for transactional schema migrations, row-level locking, and point-in-time backups.
5. **Rate Limiting & Brute-Force Protection:** Add IP/account rate limiting on `/api/v1/auth/login` and `/api/v1/copilot/chat` at the gateway or middleware level.
6. **Observability & Audit Retention:** Ship structured JSON logs to centralized monitoring and lock down `nudge_audit_logs` / `intervention_audit_logs` with append-only DB permissions.
7. **HTTPS & Secret Rotation:** Terminate TLS 1.2+ at the load balancer, enforce HSTS/CSP security headers, and rotate `SECRET_KEY` and `GEMINI_API_KEY` periodically.
8. **SSO / IdP Integration:** Replace CLI password provisioning with corporate OIDC/SAML SSO for real organisations.
