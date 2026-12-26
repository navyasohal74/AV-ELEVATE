"""Comprehensive AV Elevate HR Employee Lifecycle & Activation Test Suite.

Runs strictly against whatever DATABASE_URL is configured (always pass a temp SQLite DB).
Never hardcodes real secrets or passwords.
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
UVICORN = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
BASE = "http://127.0.0.1:8031/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_av_elevate_lifecycle.py")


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


def login(email, password=DEMO_PW):
    st, d = req("POST", "/auth/login", {"email": email, "password": password})
    return st, d


def main():
    os.chdir(BACKEND_DIR)
    sys.path.insert(0, str(BACKEND_DIR))

    # Unit check: production mode never exposes dev_activation_url when SMTP is unset
    from app.db.database import Base, SessionLocal, engine
    from app.db.migrations import ensure_additive_columns
    from app.models import ActivationToken, Department, OnboardingProfile, User, UserRole
    from app.services import employee_lifecycle_service as lc_svc

    Base.metadata.create_all(bind=engine)
    ensure_additive_columns(engine)

    proc = subprocess.Popen(
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8031"],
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

        # 1. Existing seeded accounts login cleanly
        st, aarav_login = login("aarav.mehta@elevate.local")
        assert st == 200
        aarav_tok, aarav_id = aarav_login["access_token"], aarav_login["user"]["id"]
        st, ad_login = login("rahul.verma@elevate.local")
        assert st == 200
        ad_tok, ad_id = ad_login["access_token"], ad_login["user"]["id"]
        st, hr_login = login("ananya.sharma@elevate.local")
        assert st == 200
        hr_tok, hr_id = hr_login["access_token"], hr_login["user"]["id"]
        print("1. SEEDED LOGINS (EMPLOYEE/MANAGER/HR) OK")

        # 2. Brand check on root endpoint
        with urllib.request.urlopen("http://127.0.0.1:8031/", timeout=10) as r:
            root_data = json.loads(r.read())
        assert root_data["product"] == "AV Elevate" and root_data["company"] == "AceVector"
        print("2. ROOT BRANDING (AV Elevate by AceVector) OK")

        # 3. RBAC: Employee & Manager blocked (403) from HR Employee Management
        for bad_tok in (aarav_tok, ad_tok):
            st, _ = req("GET", "/hr/management/meta", token=bad_tok)
            assert st == 403
            st, _ = req("GET", "/hr/management/employees", token=bad_tok)
            assert st == 403
            st, _ = req("POST", "/hr/management/employees", {}, token=bad_tok)
            assert st == 403
        print("3. EMPLOYEE & MANAGER ACCESS DENIAL (403) OK")

        # 4. HR fetches dropdown meta
        st, meta = req("GET", "/hr/management/meta", token=hr_tok)
        assert st == 200 and len(meta["departments"]) >= 3 and len(meta["managers"]) >= 4
        assert meta["email_delivery_configured"] is False
        tech_dept = next(d for d in meta["departments"] if d["name"] == "Technology")
        buddy_id = meta["buddies"][0]["id"]
        print("4. HR MANAGEMENT META OK")

        # 5. Missing required fields -> 422
        st, _ = req("POST", "/hr/management/employees", {"full_name": "Incomplete"}, token=hr_tok)
        assert st == 422
        print("5. MISSING REQUIRED FIELDS -> 422 OK")

        # 6. Invalid manager (employee ID) -> 400 & invalid buddy -> 404
        st, _ = req(
            "POST",
            "/hr/management/employees",
            {
                "full_name": "Bad Mgr Test",
                "email": "badmgr@acevector.local",
                "department_id": tech_dept["id"],
                "designation": "Engineer",
                "start_date": date.today().isoformat(),
                "manager_id": aarav_id,
            },
            token=hr_tok,
        )
        assert st == 400
        st, _ = req(
            "POST",
            "/hr/management/employees",
            {
                "full_name": "Bad Buddy Test",
                "email": "badbuddy@acevector.local",
                "department_id": tech_dept["id"],
                "designation": "Engineer",
                "start_date": date.today().isoformat(),
                "manager_id": ad_id,
                "buddy_id": 999999,
            },
            token=hr_tok,
        )
        assert st == 404
        print("6. INVALID MANAGER (400) & INVALID BUDDY (404) REJECTED OK")

        # 7. Successful employee creation (pending activation + auto 90-day onboarding)
        new_email = "priya.nair@acevector.local"
        st, created = req(
            "POST",
            "/hr/management/employees",
            {
                "full_name": "Priya Nair",
                "email": new_email,
                "department_id": tech_dept["id"],
                "designation": "Software Engineer I",
                "start_date": date.today().isoformat(),
                "manager_id": ad_id,
                "buddy_id": buddy_id,
            },
            token=hr_tok,
        )
        assert st == 201, f"Create failed: {st} {created}"
        emp = created["employee"]
        new_emp_id = emp["employee_id"]
        gen = created["onboarding_generated"]
        assert gen["tasks_created"] == 20
        assert gen["milestones_created"] == 5
        assert gen["documents_created"] == 5
        assert gen["resources_assigned"] >= 1
        assert emp["account_status"] == "pending_activation" and emp["is_active"] is False
        assert emp["role"] == "employee" and emp["created_by_name"] == "Ananya Sharma"
        assert created["activation"]["email_delivery"]["sent"] is False
        dev_url = created["activation"]["dev_activation_url"]
        assert dev_url and "token=" in dev_url
        raw_token = dev_url.split("token=")[1]
        print("7. EMPLOYEE CREATION + AUTO 90-DAY ONBOARDING OK:", gen)

        # 8. Raw token NOT stored in DB (only SHA-256 hash) + duplicate email 409
        db = SessionLocal()
        try:
            tok_row = db.query(ActivationToken).filter_by(user_id=new_emp_id).first()
            assert tok_row is not None and tok_row.token_hash != raw_token and len(tok_row.token_hash) == 64
            # Idempotent re-generation creates 0 duplicates
            prof = db.query(OnboardingProfile).filter_by(employee_id=new_emp_id).first()
            user_row = db.get(User, new_emp_id)
            rerun = lc_svc._generate_onboarding_for_profile(
                db,
                profile=prof,
                employee=user_row,
                department_name="Technology",
                hr_actor_id=hr_id,
            )
            assert rerun["tasks_created"] == 0 and rerun["milestones_created"] == 0 and rerun["documents_created"] == 0
        finally:
            db.close()

        st, _ = req(
            "POST",
            "/hr/management/employees",
            {
                "full_name": "Priya Duplicate",
                "email": new_email.upper(),
                "department_id": tech_dept["id"],
                "designation": "Engineer",
                "start_date": date.today().isoformat(),
                "manager_id": ad_id,
            },
            token=hr_tok,
        )
        assert st == 409
        print("8. HASHED TOKEN ONLY + NO DUPLICATE TASKS + DUPLICATE EMAIL (409) OK")

        # 9. Pending activation cannot log in
        st, _ = login(new_email, "SomePassword!123")
        assert st == 401
        print("9. PENDING ACTIVATION LOGIN BLOCKED (401) OK")

        # 10. Invalid & expired tokens rejected; valid token verified
        st, bad_v = req("GET", "/auth/activate/verify?token=invalid_short_or_unknown_token_123456")
        assert st == 200 and bad_v["valid"] is False
        st, good_v = req("GET", f"/auth/activate/verify?token={raw_token}")
        assert st == 200 and good_v["valid"] is True and good_v["email"] == new_email

        # Test reissue invalidates old token
        st, reissued = req("POST", f"/hr/management/employees/{new_emp_id}/activation-invite", {}, token=hr_tok)
        assert st == 200 and reissued["dev_activation_url"]
        raw_token_2 = reissued["dev_activation_url"].split("token=")[1]
        st, old_v = req("GET", f"/auth/activate/verify?token={raw_token}")
        assert st == 200 and old_v["valid"] is False

        # Test expired token rejection directly via DB timestamp
        db = SessionLocal()
        try:
            t2 = db.query(ActivationToken).filter_by(user_id=new_emp_id, revoked_at=None, used_at=None).first()
            orig_exp = t2.expires_at
            t2.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
            db.commit()
        finally:
            db.close()

        st, exp_v = req("GET", f"/auth/activate/verify?token={raw_token_2}")
        assert st == 200 and exp_v["valid"] is False
        st, _ = req("POST", "/auth/activate", {"token": raw_token_2, "password": "NewUser!2026", "confirm_password": "NewUser!2026"})
        assert st == 400

        # Restore expiration
        db = SessionLocal()
        try:
            t2 = db.query(ActivationToken).filter_by(user_id=new_emp_id, revoked_at=None, used_at=None).first()
            t2.expires_at = orig_exp
            db.commit()
        finally:
            db.close()
        print("10. INVALID, REVOKED & EXPIRED TOKENS REJECTED OK")

        # 11. Activate account -> Argon2id hash -> reused token rejected
        new_pw = "PriyaActive!2026"
        st, act = req("POST", "/auth/activate", {"token": raw_token_2, "password": new_pw, "confirm_password": new_pw})
        assert st == 200 and act["status"] == "ok"

        db = SessionLocal()
        try:
            u = db.get(User, new_emp_id)
            assert u.hashed_password and u.hashed_password.startswith("$argon2id$")
            assert u.is_active is True and u.account_status == "active"
        finally:
            db.close()

        st, _ = req("POST", "/auth/activate", {"token": raw_token_2, "password": "AnotherPassword!1", "confirm_password": "AnotherPassword!1"})
        assert st == 400
        print("11. ARGON2ID ACTIVATION + REUSED TOKEN BLOCKED (400) OK")

        # 12. Newly activated employee logs in & accesses own onboarding (blocked from HR/Manager)
        st, priya_login = login(new_email, new_pw)
        assert st == 200
        priya_tok = priya_login["access_token"]
        st, priya_ov = req("GET", f"/employee/{new_emp_id}/overview", token=priya_tok)
        assert st == 200 and priya_ov["stats"]["total_tasks"] == 20
        st, _ = req("GET", f"/employee/{aarav_id}/overview", token=priya_tok)
        assert st == 403
        st, _ = req("GET", "/hr/management/employees", token=priya_tok)
        assert st == 403
        print("12. NEW EMPLOYEE DASHBOARD & RBAC ISOLATION OK")

        # 13. Cross-dashboard: HR directory, Manager team & Copilot context reflect Priya
        st, hr_dir = req("GET", f"/hr/management/employees?search={new_email}", token=hr_tok)
        assert st == 200 and len(hr_dir) == 1 and hr_dir[0]["account_status"] == "active"
        st, ad_team = req("GET", f"/manager/{ad_id}/employees", token=ad_tok)
        assert st == 200 and any(m["employee_id"] == new_emp_id for m in ad_team)
        st, priya_cop = req("GET", "/copilot/context?scope=employee", token=priya_tok)
        assert st == 200 and priya_cop["context_summary"]["employee"] == "Priya Nair"
        st, _ = req("GET", "/copilot/context?scope=hr", token=priya_tok)
        assert st == 403
        print("13. CROSS-DASHBOARD (HR DIR / MANAGER TEAM / COPILOT) OK")

        # 14. Edit permitted field + deactivate blocks login (401)
        st, upd = req("PATCH", f"/hr/management/employees/{new_emp_id}", {"designation": "Software Engineer II", "is_active": False}, token=hr_tok)
        assert st == 200 and upd["designation"] == "Software Engineer II" and upd["account_status"] == "deactivated"
        st, _ = login(new_email, new_pw)
        assert st == 401
        print("14. HR EDIT + DEACTIVATED LOGIN REJECTED (401) OK")

        # 15. Production mode never returns raw dev_activation_url
        db = SessionLocal()
        try:
            hr_user = db.get(User, hr_id)
            emp_user = db.get(User, new_emp_id)
            fake_prod = type("S", (), {
                "app_env": "production",
                "frontend_base_url": "https://elevate.acevector.example",
                "activation_token_expire_hours": 48,
                "smtp_host": "",
                "smtp_from_email": "",
            })()
            with patch.object(lc_svc, "get_settings", return_value=fake_prod):
                prod_inv = lc_svc._issue_activation_token(db, employee=emp_user, actor_hr=hr_user)
                assert prod_inv["dev_activation_url"] is None and prod_inv["email_delivery"]["sent"] is False
            db.rollback()
        finally:
            db.close()
        print("15. PRODUCTION MODE HIDES RAW DEV LINK OK")

        print("ALL 15 AV ELEVATE LIFECYCLE & SECURITY CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
