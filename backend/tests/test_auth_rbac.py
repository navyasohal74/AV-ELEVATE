import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt

BACKEND_DIR = Path(__file__).resolve().parent.parent
UVICORN = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
BASE = "http://127.0.0.1:8021/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_auth_rbac.py")


def req(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw.decode("utf-8", errors="ignore")


def login(email, password=DEMO_PW):
    return req("POST", "/auth/login", {"email": email, "password": password})


def main():
    proc = subprocess.Popen(
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8021"],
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

        st, health = req("GET", "/health")
        assert st == 200 and health["status"] == "ok"
        print("0. HEALTH OK:", health)

        # 1. Valid employee login
        st, dev_auth = login("aarav.mehta@elevate.local")
        assert st == 200 and dev_auth["user"]["role"] == "employee"
        assert "hashed_password" not in json.dumps(dev_auth)
        aarav_tok = dev_auth["access_token"]
        aarav_id = dev_auth["user"]["id"]
        print("1. EMPLOYEE LOGIN OK (no password hash leaked)")

        st, isha_auth = login("priya.nair@elevate.local")
        assert st == 200
        priya_id = isha_auth["user"]["id"]

        # 2. Valid manager login
        st, aditya_auth = login("rahul.verma@elevate.local")
        assert st == 200 and aditya_auth["user"]["role"] == "manager"
        rahul_tok = aditya_auth["access_token"]
        rahul_id = aditya_auth["user"]["id"]
        print("2. MANAGER LOGIN OK")

        st, rhea_auth = login("neha.kapoor@elevate.local")
        assert st == 200
        neha_id = rhea_auth["user"]["id"]

        # 3. Valid HR login
        st, sonal_auth = login("ananya.sharma@elevate.local")
        assert st == 200 and sonal_auth["user"]["role"] == "hr"
        ananya_tok = sonal_auth["access_token"]
        ananya_id = sonal_auth["user"]["id"]
        print("3. HR LOGIN OK")

        # 4. Invalid password returns 401
        st, _ = login("aarav.mehta@elevate.local", "WrongPassword123!")
        assert st == 401, f"Expected 401, got {st}"
        st, _ = login("nonexistent@elevate.local", DEMO_PW)
        assert st == 401
        print("4. INVALID CREDENTIALS -> 401 OK")

        # 5. Missing token returns 401 (anonymous blocked on all protected routes)
        for path in [
            "/auth/me",
            f"/employee/{aarav_id}/overview",
            "/employee/directory",
            f"/manager/{rahul_id}/overview",
            "/manager/directory",
            "/hr/overview",
            "/hr/employees",
        ]:
            st, _ = req("GET", path)
            assert st == 401, f"Anonymous {path} expected 401, got {st}"
        print("5. MISSING TOKEN / ANONYMOUS -> 401 OK (7 endpoints checked)")

        # 6. Invalid token returns 401
        st, _ = req("GET", "/auth/me", token="not.a.valid.jwt.token")
        assert st == 401
        print("6. INVALID TOKEN -> 401 OK")

        # 7. Expired token returns 401
        now = datetime.now(timezone.utc)
        expired_tok = jwt.encode(
            {
                "sub": str(aarav_id),
                "role": "employee",
                "email": "aarav.mehta@elevate.local",
                "type": "access",
                "iat": int((now - timedelta(hours=2)).timestamp()),
                "exp": int((now - timedelta(hours=1)).timestamp()),
            },
            "dev-only-change-before-production",
            algorithm="HS256",
        )
        st, err = req("GET", "/auth/me", token=expired_tok)
        assert st == 401 and "expired" in json.dumps(err).lower()
        print("7. EXPIRED TOKEN -> 401 OK")

        # 8. Employee can access self, CANNOT access another employee
        st, dev_ov = req("GET", f"/employee/{aarav_id}/overview", token=aarav_tok)
        assert st == 200 and dev_ov["profile"]["full_name"] == "Aarav Mehta"
        st, _ = req("GET", f"/employee/{priya_id}/overview", token=aarav_tok)
        assert st == 403
        st, _ = req("GET", f"/employee/{priya_id}/documents", token=aarav_tok)
        assert st == 403
        st, _ = req("GET", "/employee/directory", token=aarav_tok)
        assert st == 403
        print("8. EMPLOYEE SELF-ONLY ISOLATION -> 403 OK")

        # 9. Employee cannot access manager endpoints
        st, _ = req("GET", f"/manager/{rahul_id}/overview", token=aarav_tok)
        assert st == 403
        st, _ = req("GET", "/manager/buddy-candidates", token=aarav_tok)
        assert st == 403
        print("9. EMPLOYEE -> MANAGER BLOCKED (403) OK")

        # 10. Employee cannot access HR endpoints
        st, _ = req("GET", "/hr/overview", token=aarav_tok)
        assert st == 403
        st, _ = req("GET", "/hr/employees", token=aarav_tok)
        assert st == 403
        print("10. EMPLOYEE -> HR BLOCKED (403) OK")

        # 11. Manager can access assigned employee & own dashboard
        st, mgr_ov = req("GET", f"/manager/{rahul_id}/overview", token=rahul_tok)
        assert st == 200 and [t["full_name"] for t in mgr_ov["team"]] == ["Aarav Mehta"]
        st, dev_det = req("GET", f"/manager/{rahul_id}/employees/{aarav_id}", token=rahul_tok)
        assert st == 200
        print("11. MANAGER ASSIGNED EMPLOYEE ACCESS -> 200 OK")

        # 12. Manager cannot access unassigned employee or spoof another manager_id
        st, _ = req("GET", f"/manager/{rahul_id}/employees/{priya_id}", token=rahul_tok)
        assert st == 403
        st, _ = req("GET", f"/manager/{neha_id}/overview", token=rahul_tok)
        assert st == 403
        print("12. MANAGER UNASSIGNED & SPOOFED MANAGER_ID -> 403 OK")

        # 13. Manager cannot update employee-owned task
        all_tasks = [t for p in dev_det["phases"] for t in p["tasks"]]
        emp_task = [t for t in all_tasks if t["owner_type"] == "employee"][0]
        st, _ = req(
            "PATCH",
            f"/manager/{rahul_id}/employees/{aarav_id}/tasks/{emp_task['id']}",
            {"status": "pending"},
            token=rahul_tok,
        )
        assert st == 403
        print("13. MANAGER CANNOT EDIT EMPLOYEE TASK -> 403 OK")

        # 14. Manager cannot access HR administration
        st, _ = req("GET", "/hr/overview", token=rahul_tok)
        assert st == 403
        st, _ = req("GET", "/hr/interventions", token=rahul_tok)
        assert st == 403
        st, _ = req("GET", "/manager/directory", token=rahul_tok)
        assert st == 403
        print("14. MANAGER -> HR ADMIN BLOCKED (403) OK")

        # 15. HR can access org-wide endpoints AND her own assigned team (Rohan & Sneha)
        st, hr_ov = req("GET", "/hr/overview", token=ananya_tok)
        assert st == 200 and hr_ov["stats"]["total_joiners"] == 5
        st, hr_emps = req("GET", "/hr/employees", token=ananya_tok)
        assert st == 200 and len(hr_emps) == 5
        st, sonal_mgr = req("GET", f"/manager/{ananya_id}/overview", token=ananya_tok)
        assert st == 200 and sorted(t["full_name"] for t in sonal_mgr["team"]) == ["Rohan Gupta", "Sneha Iyer"]
        print("15. HR ORG-WIDE & ASSIGNED TEAM ACCESS -> 200 OK")

        # 16. GET /auth/me returns exact verified identity
        st, me = req("GET", "/auth/me", token=aarav_tok)
        assert st == 200 and me["email"] == "aarav.mehta@elevate.local" and me["role"] == "employee"
        print("16. /AUTH/ME IDENTITY OK:", me["full_name"], me["role"])

        # 17. Logout revokes JWT server-side (token_version increment)
        st, lo = req("POST", "/auth/logout", {}, token=aarav_tok)
        assert st == 200 and lo["status"] == "ok"
        st, _ = req("GET", "/auth/me", token=aarav_tok)
        assert st == 401, "Logged-out JWT must be rejected with 401"
        st, dev_relogin = login("aarav.mehta@elevate.local")
        assert st == 200
        aarav_tok = dev_relogin["access_token"]
        print("17. LOGOUT REVOKES JWT SERVER-SIDE OK")

        # 18. Cross-dashboard Phase 1-3 workflow works with JWT (Aarav 75 -> 80 -> 75%)
        fb_task = [t for t in all_tasks if "Manager feedback" in t["title"]][0]
        st, upd = req(
            "PATCH",
            f"/manager/{rahul_id}/employees/{aarav_id}/tasks/{fb_task['id']}",
            {"status": "completed"},
            token=rahul_tok,
        )
        assert st == 200 and upd["overall_progress_percent"] == 80
        st, dev_after = req("GET", f"/employee/{aarav_id}/overview", token=aarav_tok)
        assert st == 200 and dev_after["profile"]["progress_percent"] == 80
        st, _ = req(
            "PATCH",
            f"/manager/{rahul_id}/employees/{aarav_id}/tasks/{fb_task['id']}",
            {"status": "pending"},
            token=rahul_tok,
        )
        assert st == 200
        print("18. PHASE 1-3 CROSS-DASHBOARD WORKFLOW WITH JWT OK")

        print("ALL 18 PHASE 4 AUTH & RBAC CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
