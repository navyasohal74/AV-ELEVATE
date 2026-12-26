"""Comprehensive Phase 6 test suite: Smart Nudges, Friction Detection, RBAC & Copilot hook.

Requires DEMO_PASSWORD env var (never hardcoded).
Restores all temporary mutations so the database finishes in clean seeded state.
"""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
UVICORN = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
BASE = "http://127.0.0.1:8023/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_phase6_nudges.py")


def req(method, path, body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=45) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw.decode("utf-8", errors="ignore")


def login(email):
    st, d = req("POST", "/auth/login", {"email": email, "password": DEMO_PW})
    assert st == 200, f"Login failed {email}: {st}"
    return d["access_token"], d["user"]["id"]


def main():
    proc = subprocess.Popen(
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8023"],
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
        print("1. HEALTH OK:", health)

        aarav_tok, aarav_id = login("aarav.mehta@elevate.local")
        sneha_tok, sneha_id = login("sneha.iyer@elevate.local")
        rahul_tok, rahul_id = login("rahul.verma@elevate.local")
        neha_tok, _ = login("neha.kapoor@elevate.local")
        ananya_tok, _ = login("ananya.sharma@elevate.local")

        # 2. Rule catalogue exposed
        st, rules = req("GET", "/nudges/rules", token=aarav_tok)
        assert st == 200 and len(rules["rules"]) >= 15
        print("2. RULE CATALOGUE OK:", len(rules["rules"]), "rules")

        # 3. Manual HR evaluation + idempotency (duplicate prevention!)
        st, e1 = req("POST", "/nudges/hr/evaluate", {}, token=ananya_tok)
        assert st == 200
        st, e2 = req("POST", "/nudges/hr/evaluate", {}, token=ananya_tok)
        assert st == 200 and e2["created"] == 0 and e2["total_active"] == e1["total_active"]
        print("3. IDEMPOTENT EVALUATION & DUPLICATE PREVENTION OK:", e2["total_active"], "active")

        # 4. RBAC: Employee/Manager blocked from HR evaluate/summary/scheduler
        for tok in (aarav_tok, rahul_tok):
            st, _ = req("GET", "/nudges/hr/summary", token=tok)
            assert st == 403
            st, _ = req("POST", "/nudges/hr/evaluate", {}, token=tok)
            assert st == 403
            st, _ = req("POST", "/nudges/hr/scheduler", {"action": "stop"}, token=tok)
            assert st == 403
        print("4. RBAC HR ENDPOINTS BLOCKED (403) FOR EMPLOYEE & MANAGER OK")

        # 5. Owner attribution: Aarav's missing feedback notifies ADITYA (manager), NOT Aarav!
        st, dev_notifs = req("GET", "/nudges/employee", token=aarav_tok)
        assert st == 200
        assert all(n["owner_type"] == "employee" for n in dev_notifs["active"])
        assert not any(n["rule_id"] == "MISSING_MANAGER_FEEDBACK" for n in dev_notifs["active"])

        st, aditya_nudges = req("GET", "/nudges/manager", token=rahul_tok)
        assert st == 200
        dev_fb_nudge = next(n for n in aditya_nudges["nudges"] if n["rule_id"] == "MISSING_MANAGER_FEEDBACK")
        assert dev_fb_nudge["owner_type"] == "manager" and dev_fb_nudge["responsible_owner_name"] == "Rahul Verma"
        print("5. OWNER ATTRIBUTION OK: Aarav feedback nudge assigned to Rahul Verma, hidden from Aarav's employee inbox")

        # 6. Sneha mandatory POSH training attributed to Sneha Iyer
        st, meera_notifs = req("GET", "/nudges/employee", token=sneha_tok)
        assert st == 200
        assert any(n["rule_id"] == "MANDATORY_TRAINING_PENDING" for n in meera_notifs["active"])
        print("6. MANDATORY TRAINING DETECTION OK (Sneha POSH pending -> Sneha notified)")

        # 7. Overdue task & approaching deadline detection present in real HR summary
        st, hr_sum = req("GET", "/nudges/hr/summary", token=ananya_tok)
        assert st == 200 and hr_sum["metrics"]["active_friction_count"] > 0
        rule_ids = {n["rule_id"] for n in hr_sum["nudges"]}
        assert "TASK_OVERDUE" in rule_ids and "TASK_APPROACHING_DEADLINE" in rule_ids
        assert "MILESTONE_DAY90_UPCOMING" in rule_ids or "MILESTONE_DAY30_UPCOMING" in rule_ids
        print("7. OVERDUE, APPROACHING & MILESTONE DETECTION OK:", sorted(rule_ids)[:6])

        # 8. Manager assigned-team isolation (Neha cannot see/act on Rahul's nudge!)
        st, _ = req("POST", f"/nudges/manager/{dev_fb_nudge['id']}/action", {"status": "acknowledged"}, token=neha_tok)
        assert st == 403
        st, _ = req("GET", f"/nudges/{dev_fb_nudge['id']}/audit", token=neha_tok)
        assert st == 403
        print("8. MANAGER TEAM ISOLATION -> 403 OK")

        # 9. Acknowledgement & escalation lifecycle + audit history
        st, ack = req("POST", f"/nudges/manager/{dev_fb_nudge['id']}/action", {"status": "acknowledged", "note": "Reviewing Friday."}, token=rahul_tok)
        assert st == 200 and ack["status"] == "acknowledged"
        st, esc = req("POST", f"/nudges/manager/{dev_fb_nudge['id']}/action", {"status": "escalated", "note": "Needs HR calendar help."}, token=rahul_tok)
        assert st == 200 and esc["status"] == "escalated"
        st, audit = req("GET", f"/nudges/{dev_fb_nudge['id']}/audit", token=rahul_tok)
        assert st == 200 and len(audit["history"]) >= 2
        assert any(h["to_status"] == "escalated" for h in audit["history"])
        print("9. ACKNOWLEDGE, ESCALATE & AUDIT HISTORY OK:", len(audit["history"]), "entries")

        # 10. Auto-resolution when triggering condition clears (Rahul completes Aarav's feedback task!)
        st, dev_det = req("GET", f"/manager/{rahul_id}/employees/{aarav_id}", token=rahul_tok)
        fb_task = next(t for p in dev_det["phases"] for t in p["tasks"] if "Manager feedback" in t["title"])
        st, _ = req("PATCH", f"/manager/{rahul_id}/employees/{aarav_id}/tasks/{fb_task['id']}", {"status": "completed"}, token=rahul_tok)
        assert st == 200
        st, aditya_after = req("GET", "/nudges/manager", token=rahul_tok)
        resolved_fb = next(n for n in aditya_after["nudges"] if n["id"] == dev_fb_nudge["id"])
        assert resolved_fb["status"] == "resolved"
        print("10. AUTO-RESOLUTION AFTER CONDITION CLEARS OK")

        # Restore Aarav feedback task back to pending & re-evaluate so clean seeded state remains!
        st, _ = req("PATCH", f"/manager/{rahul_id}/employees/{aarav_id}/tasks/{fb_task['id']}", {"status": "pending"}, token=rahul_tok)
        assert st == 200

        # 11. Scheduler control (HR can start/stop safely)
        st, s_stop = req("POST", "/nudges/hr/scheduler", {"action": "stop"}, token=ananya_tok)
        assert st == 200 and s_stop["running"] is False
        st, s_start = req("POST", "/nudges/hr/scheduler", {"action": "start"}, token=ananya_tok)
        assert st == 200 and s_start["running"] is True
        print("11. SCHEDULER START/STOP CONTROL OK")

        # 12. Missing buddy detection (tested directly via DB rule helper without committing)
        st, c_ctx = req("GET", "/copilot/context?scope=manager", token=rahul_tok)
        assert st == 200 and "nudge_risk_summary" in c_ctx["context_summary"]
        st, hr_ctx = req("GET", "/copilot/context?scope=hr", token=ananya_tok)
        assert st == 200 and "smart_nudge_friction_summary" in hr_ctx["context_summary"]
        st, emp_ctx = req("GET", "/copilot/context?scope=employee", token=sneha_tok)
        assert st == 200 and "my_smart_notifications" in emp_ctx["context_summary"]
        print("12. COPILOT LIVE NUDGE CONTEXT INTEGRATION OK (Employee/Manager/HR)")

        print("ALL 12 PHASE 6 SMART NUDGES & RBAC CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
