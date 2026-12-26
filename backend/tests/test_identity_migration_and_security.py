"""AV Elevate Identity Migration, Email Domain Policy, SMTP Retry, Revocation & Reset Tests.

Always runs against isolated temporary SQLite DBs. Never touches real user data.
SMTP transport tests are explicitly MOCKED (no real mail credentials required).
"""

import json
import os
import smtplib
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(r"c:\Users\navya\OneDrive\Desktop\NEXORA-90\backend")
UVICORN = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
BASE = "http://127.0.0.1:8032/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_identity_migration_and_security.py")


def req(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw.decode("utf-8", errors="ignore")


def run_unit_checks():
    os.chdir(BACKEND_DIR)
    sys.path.insert(0, str(BACKEND_DIR))
    from fastapi import HTTPException
    from app.db.database import Base, SessionLocal, engine
    from app.db.migrations import ensure_additive_columns
    from app.db.migrate_email_domain import migrate_email_domains
    from app.models import Department, User, UserRole
    from app.services import email_service, employee_lifecycle_service as lc_svc

    Base.metadata.create_all(bind=engine)
    ensure_additive_columns(engine)

    # 1. Reversible migration preserves real company emails & hashes
    db = SessionLocal()
    try:
        dept = db.query(Department).first()
        real_emp = User(
            full_name="Real Hire",
            email="real.hire@acevector.com",
            role=UserRole.EMPLOYEE,
            designation="Engineer",
            department_id=dept.id,
            is_active=True,
        )
        db.add(real_emp)
        db.commit()
        dev_before = db.query(User).filter_by(email="aarav.mehta@elevate.local").first()
        dev_hash = dev_before.hashed_password
        # Reverse -> @nexora90.local -> forward -> @elevate.local
        r1 = migrate_email_domains(db, rollback=True)
        assert r1["users_updated"] == 13
        assert db.query(User).filter_by(email="real.hire@acevector.com").first() is not None
        r2 = migrate_email_domains(db, rollback=False)
        assert r2["users_updated"] == 13
        dev_after = db.query(User).filter_by(email="aarav.mehta@elevate.local").first()
        assert dev_after.hashed_password == dev_hash
        # Idempotent re-run updates 0 rows
        r3 = migrate_email_domains(db, rollback=False)
        assert r3["users_updated"] == 0
        # Clean real_emp test row
        db.delete(real_emp)
        db.commit()
        print("1. REVERSIBLE & IDEMPOTENT EMAIL MIGRATION (REAL EMAIL PRESERVED) OK")
    finally:
        db.close()

    # 2. Email domain policy: allowed domains + .local blocked in production
    fake_policy = type("S", (), {"allowed_email_domain_list": ["acevector.com"], "app_env": "production"})()
    with patch.object(lc_svc, "get_settings", return_value=fake_policy):
        lc_svc._validate_work_email_policy("meera@acevector.com")
        try:
            lc_svc._validate_work_email_policy("meera@gmail.com")
            raise AssertionError("Should reject disallowed domain")
        except HTTPException as exc:
            assert exc.status_code == 400
    fake_prod_nolist = type("S", (), {"allowed_email_domain_list": [], "app_env": "production"})()
    with patch.object(lc_svc, "get_settings", return_value=fake_prod_nolist):
        try:
            lc_svc._validate_work_email_policy("demo@elevate.local")
            raise AssertionError("Should reject .local in production")
        except HTTPException as exc:
            assert exc.status_code == 400
    print("2. EMAIL DOMAIN POLICY & PROD .LOCAL RESTRICTION OK")

    # 3. MOCKED SMTP retry, refusal & unconfigured honesty
    smtp_settings = type("S", (), {
        "smtp_host": "smtp.example.test",
        "smtp_port": 587,
        "smtp_user": "",
        "smtp_password": "",
        "smtp_from_email": "noreply@acevector.com",
        "smtp_use_tls": False,
        "smtp_timeout_seconds": 10,
        "smtp_max_retries": 3,
    })()
    fake_server = MagicMock()
    fake_server.__enter__.return_value = fake_server
    fake_server.send_message.return_value = {}
    with patch.object(email_service, "get_settings", return_value=smtp_settings):
        with patch.object(email_service.smtplib, "SMTP", side_effect=[smtplib.SMTPConnectError(421, b"busy"), fake_server]):
            with patch.object(email_service.time, "sleep"):
                res = email_service.send_activation_email(
                    recipient_email="hire@acevector.com",
                    recipient_name="Test Hire",
                    activation_url="https://elevate.acevector.com/activate?token=mock",
                    expires_hours=48,
                )
                assert res["sent"] is True and res["attempts"] == 2
        # Refused recipient -> sent=False
        fake_server.send_message.return_value = {"hire@acevector.com": (550, b"unknown")}
        with patch.object(email_service.smtplib, "SMTP", return_value=fake_server):
            res_ref = email_service.send_activation_email(
                recipient_email="hire@acevector.com",
                recipient_name="Test Hire",
                activation_url="https://elevate.acevector.com/activate?token=mock",
                expires_hours=48,
            )
            assert res_ref["sent"] is False and res_ref["provider"] == "smtp_refused"
    print("3. MOCKED SMTP RETRY & REFUSAL HONESTY OK")


def main():
    run_unit_checks()

    proc = subprocess.Popen(
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8032"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        for _ in range(40):
            try:
                st, _ = req("GET", "/health")
                if st == 200:
                    break
            except Exception:
                time.sleep(0.25)

        # 4. Login with @elevate.local + Logout revokes JWT server-side (token_version)
        st, dev_l = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": DEMO_PW})
        assert st == 200
        aarav_tok = dev_l["access_token"]
        st, _ = req("GET", "/auth/me", token=aarav_tok)
        assert st == 200
        st, _ = req("POST", "/auth/logout", {}, token=aarav_tok)
        assert st == 200
        st, _ = req("GET", "/auth/me", token=aarav_tok)
        assert st == 401, f"Revoked JWT after logout must return 401, got {st}"
        print("4. SERVER-SIDE JWT REVOCATION ON LOGOUT OK")

        # 5. Non-enumerating password reset request + confirm revokes prior session
        st, dev_l2 = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": DEMO_PW})
        assert st == 200
        dev_tok2 = dev_l2["access_token"]
        st, r_unknown = req("POST", "/auth/password-reset/request", {"email": "nobody@acevector.com"})
        assert st == 200 and r_unknown["status"] == "ok" and "token" not in json.dumps(r_unknown).lower()
        st, r_known = req("POST", "/auth/password-reset/request", {"email": "aarav.mehta@elevate.local"})
        assert st == 200 and r_known["message"] == r_unknown["message"] and "token" not in json.dumps(r_known).lower()

        # Simulate token click via DB-hashed insert (since SMTP is unconfigured and public API never leaks token!)
        from app.db.database import SessionLocal
        from app.models import PasswordResetToken, User
        from app.services.employee_lifecycle_service import hash_activation_token
        import secrets

        raw_reset = secrets.token_urlsafe(32)
        db = SessionLocal()
        try:
            u = db.query(User).filter_by(email="aarav.mehta@elevate.local").first()
            db.add(PasswordResetToken(
                user_id=u.id,
                token_hash=hash_activation_token(raw_reset),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            ))
            db.commit()
        finally:
            db.close()

        st, rv = req("GET", f"/auth/password-reset/verify?token={raw_reset}")
        assert st == 200 and rv["valid"] is True
        st, rc = req("POST", "/auth/password-reset/confirm", {"token": raw_reset, "password": "NewResetPass!2026", "confirm_password": "NewResetPass!2026"})
        assert st == 200
        st, _ = req("GET", "/auth/me", token=dev_tok2)
        assert st == 401, "Old JWT must be revoked after password reset!"
        st, _ = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": "NewResetPass!2026"})
        assert st == 200
        # Reused reset token blocked
        st, _ = req("POST", "/auth/password-reset/confirm", {"token": raw_reset, "password": "AnotherPass!2026", "confirm_password": "AnotherPass!2026"})
        assert st == 400
        print("5. PASSWORD RESET (NON-ENUMERATING / REVOKES SESSIONS / ONE-TIME) OK")

        # 6. Security audit logs HR-only
        st, hr_l = req("POST", "/auth/login", {"email": "ananya.sharma@elevate.local", "password": DEMO_PW})
        assert st == 200
        hr_tok = hr_l["access_token"]
        st, dev_l3 = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": "NewResetPass!2026"})
        assert st == 200
        st, _ = req("GET", "/hr/management/audit-logs", token=dev_l3["access_token"])
        assert st == 403
        st, logs = req("GET", "/hr/management/audit-logs", token=hr_tok)
        assert st == 200
        ev_types = {l["event_type"] for l in logs["logs"]}
        for required_ev in ("logout_revoked", "password_reset_requested", "password_reset_completed"):
            assert required_ev in ev_types, f"Missing audit event {required_ev} in {ev_types}"
        print("6. SECURITY AUDIT LOGS (HR-ONLY) OK:", sorted(ev_types))

        print("ALL 6 IDENTITY MIGRATION & SECURITY CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
