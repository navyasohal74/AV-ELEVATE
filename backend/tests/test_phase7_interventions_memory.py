"""Comprehensive Phase 7 test suite: Agentic Interventions, Safe Execution & Onboarding Memory.

Uses real Gemini recommendation generation on one real nudge proposal,
and restores every temporary test row so the database finishes clean.
Requires DEMO_PASSWORD env var (never hardcoded).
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
BASE = "http://127.0.0.1:8024/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_phase7_interventions_memory.py")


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
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8024"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    created_int_ids = []
    created_task_ids = []
    created_goal_ids = []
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
        sneha_tok, _ = login("sneha.iyer@elevate.local")
        rahul_tok, _ = login("rahul.verma@elevate.local")
        neha_tok, _ = login("neha.kapoor@elevate.local")
        ananya_tok, _ = login("ananya.sharma@elevate.local")

        # Ensure deterministic rule-based nudges are evaluated before testing interventions
        st_eval, _ = req("POST", "/nudges/hr/evaluate", {}, token=ananya_tok)
        assert st_eval == 200

        # 2. Find Aarav's real MISSING_MANAGER_FEEDBACK nudge & propose via Gemini
        st, ad_nudges = req("GET", "/nudges/manager", token=rahul_tok)
        assert st == 200
        dev_fb_nudge = next(n for n in ad_nudges["nudges"] if n["rule_id"] == "MISSING_MANAGER_FEEDBACK" and n["status"] != "resolved")
        st, proposed = req("POST", "/interventions/propose", {"nudge_id": dev_fb_nudge["id"], "use_gemini": True}, token=rahul_tok)
        assert st == 201, f"Propose failed: {st} {proposed}"
        int_id = proposed["id"]
        created_int_ids.append(int_id)
        assert proposed["status"] == "awaiting_approval"
        assert proposed["owner_name"] == "Rahul Verma"
        assert len(proposed["evidence"]) >= 2
        print("2. INTERVENTION PROPOSED FROM REAL NUDGE OK: ai_generated=", proposed["ai_generated"], "id=", int_id)

        # 3. Duplicate proposal prevention (idempotency key)
        st, dup = req("POST", "/interventions/propose", {"nudge_id": dev_fb_nudge["id"], "use_gemini": False}, token=rahul_tok)
        assert st == 201 and dup["id"] == int_id
        print("3. DUPLICATE PROPOSAL PREVENTED OK")

        # 4. Manager unassigned denial (Neha cannot approve Rahul's intervention or propose for Aarav!)
        st, _ = req("POST", f"/interventions/{int_id}/decision", {"action": "approve"}, token=neha_tok)
        assert st == 403
        st, _ = req("POST", "/interventions/propose", {"nudge_id": dev_fb_nudge["id"], "use_gemini": False}, token=neha_tok)
        assert st == 403
        st, _ = req("GET", f"/interventions/{int_id}/audit", token=neha_tok)
        assert st == 403
        print("4. MANAGER UNASSIGNED DENIAL -> 403 OK")

        # 5. Employee cannot approve/execute/view internal audit
        st, _ = req("POST", f"/interventions/{int_id}/decision", {"action": "approve"}, token=aarav_tok)
        assert st == 403
        st, _ = req("GET", f"/interventions/{int_id}/audit", token=aarav_tok)
        assert st == 403
        print("5. EMPLOYEE APPROVAL & AUDIT DENIAL -> 403 OK")

        # 6. Unapproved intervention CANNOT execute
        st, _ = req("POST", f"/interventions/{int_id}/decision", {"action": "execute"}, token=rahul_tok)
        assert st == 400
        print("6. UNAPPROVED EXECUTION BLOCKED -> 400 OK")

        # 7. Request changes -> Approve -> Execute -> Duplicate Execute Blocked (409)
        st, chg = req("POST", f"/interventions/{int_id}/decision", {"action": "request_changes", "note": "Keep focus on technical feedback."}, token=rahul_tok)
        assert st == 200 and chg["status"] == "changes_requested"
        st, appr = req("POST", f"/interventions/{int_id}/decision", {"action": "approve", "note": "Approved after scoping."}, token=rahul_tok)
        assert st == 200 and appr["status"] == "approved"
        st, _ = req("POST", f"/interventions/{int_id}/decision", {"action": "approve"}, token=rahul_tok)
        assert st == 400  # Duplicate approval blocked
        st, ex = req("POST", f"/interventions/{int_id}/decision", {"action": "execute"}, token=rahul_tok)
        assert st == 200 and ex["execution_status"] == "executed"
        if ex["execution_result"] and ex["execution_result"].get("task_id"):
            created_task_ids.append(ex["execution_result"]["task_id"])
        st, _ = req("POST", f"/interventions/{int_id}/decision", {"action": "execute"}, token=rahul_tok)
        assert st == 409, f"Duplicate execution should be 409, got {st}"
        print("7. APPROVE -> EXECUTE ONCE -> DUPLICATE BLOCKED (409) OK")

        # 8. Employee sees approved/executed support action (no internal hypothesis/audit!)
        st, emp_act = req("GET", "/interventions/employee", token=aarav_tok)
        assert st == 200
        found = next((a for a in emp_act["support_actions"] if a["id"] == int_id), None)
        assert found is not None and "root_cause_hypothesis" not in found
        print("8. EMPLOYEE SUPPORT ACTION VIEW (PRIVATE NOTES HIDDEN) OK")

        # 9. Audit history captures full immutable trail
        st, aud = req("GET", f"/interventions/{int_id}/audit", token=rahul_tok)
        events = [h["event_type"] for h in aud["history"]]
        for ev in ("created", "changes_requested", "approved", "executed"):
            assert ev in events, f"Missing event {ev} in {events}"
        print("9. IMMUTABLE AUDIT TRAIL OK:", events)

        # 10. Rejected intervention CANNOT execute (test on Sneha's POSH nudge via Ananya HR!)
        st, sneha_n = req("GET", "/nudges/employee", token=sneha_tok)
        posh_n = next(n for n in sneha_n["active"] if n["rule_id"] == "MANDATORY_TRAINING_PENDING")
        st, int2 = req("POST", "/interventions/propose", {"nudge_id": posh_n["id"], "use_gemini": False}, token=ananya_tok)
        assert st == 201
        created_int_ids.append(int2["id"])
        # Reject without reason must fail 400
        st, _ = req("POST", f"/interventions/{int2['id']}/decision", {"action": "reject"}, token=ananya_tok)
        assert st == 400
        st, rej = req("POST", f"/interventions/{int2['id']}/decision", {"action": "reject", "note": "Handled manually in HR office hours."}, token=ananya_tok)
        assert st == 200 and rej["status"] == "rejected"
        st, _ = req("POST", f"/interventions/{int2['id']}/decision", {"action": "execute"}, token=ananya_tok)
        assert st == 400
        print("10. REJECT (REASON REQUIRED) & CANNOT EXECUTE OK")

        # 11. HR Intervention Outcome Metrics
        st, hr_sum = req("GET", "/interventions/hr/summary", token=ananya_tok)
        assert st == 200 and hr_sum["metrics"]["approval_rate_percent"] is not None
        assert "causation" in hr_sum["metrics"]["methodology_note"].lower()
        print("11. HR OUTCOME METRICS OK:", {k: hr_sum["metrics"][k] for k in ["total_interventions", "approval_rate_percent", "rejection_rate_percent", "executed_count"]})

        # 12. Onboarding Memory + Small-Cohort Suppression (Customer Success n=1 MUST be suppressed!)
        st, mem = req("POST", "/memory/hr/refresh", {"use_gemini": False}, token=ananya_tok)
        assert st == 200 and mem["total_themes"] >= 4
        cs = next(d for d in mem["department_comparisons"] if d["department"] == "Customer Success")
        assert cs["cohort_size"] == 1 and cs["suppressed"] is True and cs["avg_progress"] is None
        print("12. ONBOARDING MEMORY & SMALL-COHORT SUPPRESSION (CS n=1) OK")

        # 13. Manager Memory isolation & Employee blocked from HR Memory
        st, _ = req("GET", "/memory/hr", token=rahul_tok)
        assert st == 403
        st, _ = req("GET", "/memory/hr", token=aarav_tok)
        assert st == 403
        st, mgr_mem = req("GET", "/memory/manager", token=rahul_tok)
        assert st == 200 and "org_guidelines" in mgr_mem
        print("13. MEMORY RBAC & MANAGER ISOLATION OK")

        # 14. Copilot integration includes interventions & memory context
        st, c_emp = req("GET", "/copilot/context?scope=employee", token=aarav_tok)
        assert st == 200 and "my_support_actions" in c_emp["context_summary"]
        st, c_mgr = req("GET", "/copilot/context?scope=manager", token=rahul_tok)
        assert st == 200 and "pending_interventions" in c_mgr["context_summary"]
        st, c_hr = req("GET", "/copilot/context?scope=hr", token=ananya_tok)
        assert st == 200 and "onboarding_memory_themes" in c_hr["context_summary"] and "intervention_outcomes" in c_hr["context_summary"]
        print("14. COPILOT INTERVENTIONS & MEMORY CONTEXT OK")

        print("ALL 14 PHASE 7 CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        # Clean up temporary test rows cleanly
        if created_int_ids or created_task_ids or created_goal_ids:
            import sys
            os.chdir(BACKEND_DIR)
            sys.path.insert(0, str(BACKEND_DIR))
            from app.db.database import SessionLocal
            from sqlalchemy import delete
            from app.models import Goal, Intervention, OnboardingTask
            db = SessionLocal()
            try:
                if created_int_ids:
                    db.execute(delete(Intervention).where(Intervention.id.in_(created_int_ids)))
                if created_task_ids:
                    db.execute(delete(OnboardingTask).where(OnboardingTask.id.in_(created_task_ids)))
                if created_goal_ids:
                    db.execute(delete(Goal).where(Goal.id.in_(created_goal_ids)))
                db.commit()
                print("Temp test rows cleaned up cleanly.")
            finally:
                db.close()


if __name__ == "__main__":
    main()
