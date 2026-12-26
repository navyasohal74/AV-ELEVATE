"""Phase 8 QA, Security, IDOR, File Upload, Cross-Dashboard & AI Reliability Test Suite.

- Clearly separates live API checks against SQLite from MOCKED Gemini error tests.
- Restores every temporary DB/file mutation in `finally`.
- Requires DEMO_PASSWORD env var (never hardcoded).
"""

import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
UVICORN = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
BASE = "http://127.0.0.1:8028/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_phase8_qa.py")


def req(method, path, body=None, token=None, raw_body=None, extra_headers=None):
    headers = dict(extra_headers or {})
    if raw_body is not None:
        data = raw_body
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    else:
        data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            ctype = resp.headers.get("Content-Type", "")
            raw = resp.read()
            parsed = json.loads(raw) if "application/json" in ctype else raw
            return resp.status, parsed, dict(resp.headers.items())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw), dict(e.headers.items())
        except Exception:
            return e.code, raw.decode("utf-8", errors="ignore"), dict(e.headers.items())


def build_multipart(field_name, filename, content, content_type="application/octet-stream"):
    boundary = "----NexoraPhase8TestBoundary"
    parts = [
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode(),
        f"Content-Type: {content_type}\r\n\r\n".encode(),
        content,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def login(email):
    st, d, _ = req("POST", "/auth/login", {"email": email, "password": DEMO_PW})
    assert st == 200, f"Login failed {email}: {st} {d}"
    return d["access_token"], d["user"]["id"]


def run_mocked_ai_reliability_tests():
    """Explicitly MOCKED unit tests for Gemini failure handling (no real API key needed)."""
    os.chdir(BACKEND_DIR)
    sys.path.insert(0, str(BACKEND_DIR))
    from fastapi import HTTPException
    from app.services import gemini_service

    # 1. Missing GEMINI_API_KEY -> 503
    fake_settings = type("S", (), {
        "gemini_api_key": "",
        "gemini_chat_model": "gemini-3.1-flash-lite",
        "gemini_embedding_model": "gemini-embedding-001",
        "gemini_timeout_seconds": 5,
    })()
    with patch.object(gemini_service, "get_settings", return_value=fake_settings):
        try:
            gemini_service._get_client()
            raise AssertionError("Expected 503 when GEMINI_API_KEY missing")
        except HTTPException as exc:
            assert exc.status_code == 503 and "GEMINI_API_KEY" in exc.detail

    # 2. Runtime error mapping: timeout, rate limit, invalid key, unavailable model
    err_timeout = gemini_service._map_runtime_error(RuntimeError("ReadTimeout deadline exceeded"), "chat_generation")
    assert err_timeout.status_code == 504
    err_429 = gemini_service._map_runtime_error(RuntimeError("429 RESOURCE_EXHAUSTED quota"), "chat_generation")
    assert err_429.status_code == 429
    err_key = gemini_service._map_runtime_error(RuntimeError("401 API_KEY_INVALID"), "chat_generation")
    assert err_key.status_code == 503
    err_404 = gemini_service._map_runtime_error(RuntimeError("404 model NOT FOUND"), "chat_generation")
    assert err_404.status_code == 503

    # 3. Ensure raw secrets never appear in mapped error detail
    err_secret = gemini_service._map_runtime_error(RuntimeError("Connection failed with AIzaFakeSecretValue123"), "chat_generation")
    assert "AIzaFakeSecretValue123" not in err_secret.detail

    print("MOCKED AI RELIABILITY TESTS OK (missing key=503, timeout=504, 429=429, invalid key=503, 404=503, secret masked)")


def main():
    run_mocked_ai_reliability_tests()

    proc = subprocess.Popen(
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8028"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    created_int_ids = []
    created_task_ids = []
    created_feedback_ids = []
    restored_doc_snapshot = None
    uploaded_file_to_delete = None
    dev_fb_task_id = None
    rahul_id = None
    aarav_id = None
    nudge_prev_state = None
    nudge_id_tested = None

    try:
        for _ in range(40):
            try:
                st, _, _ = req("GET", "/health")
                if st == 200:
                    break
            except Exception:
                time.sleep(0.25)

        st, health, _ = req("GET", "/health")
        assert st == 200 and health["phase"] == "v1.0-ga", f"Bad health: {st} {health}"
        print("1. HEALTH v1.0-ga OK:", health)

        aarav_tok, aarav_id = login("aarav.mehta@elevate.local")
        sneha_tok, sneha_id = login("sneha.iyer@elevate.local")
        arjun_tok, kabir_id = login("kabir.malhotra@elevate.local")
        rahul_tok, rahul_id = login("rahul.verma@elevate.local")
        neha_tok, _ = login("neha.kapoor@elevate.local")
        ananya_tok, _ = login("ananya.sharma@elevate.local")

        # 2. Deprecated Phase 2 copilot stub returns 410 Gone
        st, stub, _ = req("POST", f"/employee/{aarav_id}/copilot/message", {}, token=aarav_tok)
        assert st == 410, f"Expected 410 on deprecated stub, got {st}"
        print("2. DEPRECATED COPILOT STUB -> 410 GONE OK")

        # 3. IDOR matrix across employee, manager, and HR resources
        st, dev_docs, _ = req("GET", f"/employee/{aarav_id}/documents", token=aarav_tok)
        assert st == 200 and len(dev_docs) >= 1
        dev_doc_id = dev_docs[0]["id"]
        st, _, _ = req("GET", f"/employee/{aarav_id}/documents/{dev_doc_id}/download", token=sneha_tok)
        assert st == 403
        st, _, _ = req("GET", f"/employee/{aarav_id}/profile", token=sneha_tok)
        assert st == 403
        st, _, _ = req("GET", f"/employee/{aarav_id}/development", token=sneha_tok)
        assert st == 403
        st, _, _ = req("GET", f"/employee/{aarav_id}/feedback/forms", token=sneha_tok)
        assert st == 403
        st, _, _ = req("GET", f"/manager/{rahul_id}/employees/{sneha_id}", token=rahul_tok)
        assert st == 403
        st, _, _ = req("GET", f"/manager/{rahul_id}/overview", token=neha_tok)
        assert st == 403
        st, _, _ = req("GET", "/hr/analytics", token=rahul_tok)
        assert st == 403
        print("3. IDOR MATRIX (DOCS/PROFILE/DEV/FEEDBACK/MANAGER/HR) -> ALL 403 OK")

        # 4. File Upload Security: bad extension, fake PDF magic bytes, empty file, valid PDF + attachment header
        body_exe, ctype_exe = build_multipart("file", "payload.exe", b"MZfakeexe")
        st, _, _ = req("POST", f"/employee/{aarav_id}/documents/{dev_doc_id}/upload", token=aarav_tok, raw_body=body_exe, extra_headers={"Content-Type": ctype_exe})
        assert st == 400

        body_fake_pdf, ctype_pdf = build_multipart("file", "spoofed.pdf", b"not-really-a-pdf", "application/pdf")
        st, _, _ = req("POST", f"/employee/{aarav_id}/documents/{dev_doc_id}/upload", token=aarav_tok, raw_body=body_fake_pdf, extra_headers={"Content-Type": ctype_pdf})
        assert st == 400

        body_empty, ctype_txt = build_multipart("file", "empty.txt", b"", "text/plain")
        st, _, _ = req("POST", f"/employee/{aarav_id}/documents/{dev_doc_id}/upload", token=aarav_tok, raw_body=body_empty, extra_headers={"Content-Type": ctype_txt})
        assert st == 400

        # Snapshot original doc row before valid upload test
        os.chdir(BACKEND_DIR)
        sys.path.insert(0, str(BACKEND_DIR))
        from app.db.database import SessionLocal
        from app.core.config import get_settings
        from app.models import OnboardingDocument, SmartNudge, FeedbackSurvey, Intervention, OnboardingTask
        db = SessionLocal()
        try:
            doc_row = db.get(OnboardingDocument, dev_doc_id)
            restored_doc_snapshot = {
                "id": doc_row.id,
                "original_filename": doc_row.original_filename,
                "stored_filename": doc_row.stored_filename,
                "content_type": doc_row.content_type,
                "file_size_bytes": doc_row.file_size_bytes,
                "file_url": doc_row.file_url,
                "status": doc_row.status,
                "submitted_at": doc_row.submitted_at,
            }
        finally:
            db.close()

        body_good, ctype_good = build_multipart("file", "../../evil_name.pdf", b"%PDF-1.4\n%test\n", "application/pdf")
        st, up_res, _ = req("POST", f"/employee/{aarav_id}/documents/{dev_doc_id}/upload", token=aarav_tok, raw_body=body_good, extra_headers={"Content-Type": ctype_good})
        assert st == 200 and up_res["original_filename"] == "evil_name.pdf", f"Upload sanitize failed: {up_res}"
        st, dl_bytes, dl_hdrs = req("GET", f"/employee/{aarav_id}/documents/{dev_doc_id}/download", token=aarav_tok)
        assert st == 200 and dl_bytes.startswith(b"%PDF-1.4")
        cd = dl_hdrs.get("content-disposition") or dl_hdrs.get("Content-Disposition") or ""
        assert "attachment" in cd.lower(), f"Expected attachment header, got {cd}"
        # Track uploaded file for cleanup
        db = SessionLocal()
        try:
            d2 = db.get(OnboardingDocument, dev_doc_id)
            if d2 and d2.file_url:
                uploaded_file_to_delete = Path(get_settings().upload_dir).resolve() / d2.file_url
        finally:
            db.close()
        print("4. FILE UPLOAD SECURITY (EXT/MAGIC-BYTES/EMPTY/TRAVERSAL/ATTACHMENT) OK")

        # 5. Legacy intervention /decision & nudge PATCH hardened to Phase 6/7 safety
        st, ad_n, _ = req("GET", "/nudges/manager", token=rahul_tok)
        assert st == 200
        dev_fb_nudge = next(n for n in ad_n["nudges"] if n["rule_id"] == "MISSING_MANAGER_FEEDBACK")
        nudge_id_tested = dev_fb_nudge["id"]
        nudge_prev_state = dev_fb_nudge["status"]

        st, proposed, _ = req("POST", "/interventions/propose", {"nudge_id": nudge_id_tested, "use_gemini": False}, token=rahul_tok)
        assert st == 201
        int_id = proposed["id"]
        created_int_ids.append(int_id)

        # Legacy manager decision endpoint must block unapproved execution & require reject reason & audit
        st, _, _ = req("POST", f"/manager/{rahul_id}/interventions/{int_id}/decision", {"action": "execute"}, token=rahul_tok)
        assert st == 400
        st, _, _ = req("POST", f"/manager/{rahul_id}/interventions/{int_id}/decision", {"action": "approve", "resolution_notes": "Approved via legacy route."}, token=rahul_tok)
        assert st == 200
        st, ex1, _ = req("POST", f"/manager/{rahul_id}/interventions/{int_id}/decision", {"action": "execute"}, token=rahul_tok)
        assert st == 200 and ex1["execution_status"] == "executed"
        if ex1.get("execution_result") and ex1["execution_result"].get("task_id"):
            created_task_ids.append(ex1["execution_result"]["task_id"])
        st, _, _ = req("POST", f"/hr/interventions/{int_id}/decision", {"action": "execute"}, token=ananya_tok)
        assert st == 409, f"Legacy HR route must block duplicate execute (409), got {st}"
        st, aud, _ = req("GET", f"/interventions/{int_id}/audit", token=rahul_tok)
        assert len(aud["history"]) >= 3
        print("5. LEGACY INTERVENTION ROUTES HARDENED (400/409/AUDIT) OK")

        # Legacy manager nudge PATCH writes audit log
        st, _, _ = req("PATCH", f"/manager/{rahul_id}/nudges/{nudge_id_tested}", {"status": "acknowledged"}, token=rahul_tok)
        assert st == 200
        st, naud, _ = req("GET", f"/nudges/{nudge_id_tested}/audit", token=rahul_tok)
        assert st == 200 and any(h["to_status"] == "acknowledged" for h in naud["history"])
        print("6. LEGACY NUDGE PATCH AUDITED OK")

        # 7. Small-cohort suppression in HR feedback summary (Kabir Malhotra, Customer Success n=1)
        st, arjun_fb, _ = req(
            "POST",
            f"/employee/{kabir_id}/feedback",
            {
                "feedback_type": "general",
                "satisfaction_score": 4,
                "clarity_score": 4,
                "comment": "UNIQUE_CS_CANARY_COMMENT_SHOULD_BE_SUPPRESSED",
                "responses": {},
            },
            token=arjun_tok,
        )
        assert st == 201
        created_feedback_ids.append(arjun_fb["id"])
        st, hr_fb, _ = req("GET", "/hr/feedback-summary", token=ananya_tok)
        assert st == 200
        assert "UNIQUE_CS_CANARY_COMMENT_SHOULD_BE_SUPPRESSED" not in json.dumps(hr_fb), "n=1 dept comment leaked in HR summary!"
        cs_row = next(d for d in hr_fb["by_department"] if d["department"] == "Customer Success")
        assert cs_row["suppressed_small_cohort"] is True and cs_row["avg_satisfaction"] is None
        print("7. HR FEEDBACK SUMMARY n<2 SUPPRESSION OK")

        # 8. Cross-dashboard sync: Rahul completes Aarav's manager feedback task -> Aarav, Rahul, HR & nudges sync
        st, ad_det, _ = req("GET", f"/manager/{rahul_id}/employees/{aarav_id}", token=rahul_tok)
        assert st == 200
        for ph in ad_det["phases"]:
            for t in ph["tasks"]:
                if t["owner_type"] == "manager" and "feedback" in t["title"].lower():
                    dev_fb_task_id = t["id"]
                    break
        assert dev_fb_task_id is not None
        st, before_hr, _ = req("GET", "/hr/overview", token=ananya_tok)
        before_dev_pct = next(r["progress_percent"] for r in before_hr["directory"] if r["employee_id"] == aarav_id)

        st, upd, _ = req("PATCH", f"/manager/{rahul_id}/employees/{aarav_id}/tasks/{dev_fb_task_id}", {"status": "completed"}, token=rahul_tok)
        assert st == 200 and upd["manager_feedback_pending"] is False
        st, dev_ov, _ = req("GET", f"/employee/{aarav_id}/overview", token=aarav_tok)
        assert dev_ov["profile"]["manager_feedback_pending"] is False and dev_ov["profile"]["progress_percent"] > before_dev_pct
        st, after_hr, _ = req("GET", "/hr/overview", token=ananya_tok)
        after_dev_pct = next(r["progress_percent"] for r in after_hr["directory"] if r["employee_id"] == aarav_id)
        assert after_dev_pct == dev_ov["profile"]["progress_percent"]
        print(f"8. CROSS-DASHBOARD SYNC OK (Aarav {before_dev_pct}% -> {after_dev_pct}% across Employee, Manager & HR)")

        # 9. Copilot status never leaks API key
        st, cstat, _ = req("GET", "/copilot/status", token=ananya_tok)
        assert st == 200 and "AIza" not in json.dumps(cstat) and "gemini_api_key" not in json.dumps(cstat).lower()
        print("9. COPILOT STATUS ZERO SECRET LEAKAGE OK")

        print("ALL 9 LIVE PHASE 8 QA CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

        # Restore mutated DB records cleanly
        os.chdir(BACKEND_DIR)
        sys.path.insert(0, str(BACKEND_DIR))
        from sqlalchemy import delete
        from app.db.database import SessionLocal
        from app.models import (
            FeedbackSurvey,
            Intervention,
            OnboardingDocument,
            OnboardingProfile,
            OnboardingTask,
            SmartNudge,
            TaskStatus,
        )
        from app.models.enums import HealthIndicator, NudgeStatus
        from app.services.employee_service import recalculate_profile_progress
        from app.services.nudge_engine import evaluate_profile_nudges

        db = SessionLocal()
        try:
            if restored_doc_snapshot:
                d = db.get(OnboardingDocument, restored_doc_snapshot["id"])
                if d:
                    for k, v in restored_doc_snapshot.items():
                        setattr(d, k, v)
            if dev_fb_task_id and aarav_id:
                t = db.get(OnboardingTask, dev_fb_task_id)
                if t:
                    t.status = TaskStatus.PENDING
                    t.completed_at = None
                p = db.query(OnboardingProfile).filter_by(employee_id=aarav_id).first()
                if p:
                    p.manager_feedback_pending = True
                    p.health_status = HealthIndicator.WATCH
                    db.flush()
                    recalculate_profile_progress(db, p)
            if nudge_id_tested and nudge_prev_state:
                n = db.get(SmartNudge, nudge_id_tested)
                if n:
                    n.status = NudgeStatus(nudge_prev_state)
            if created_int_ids:
                db.execute(delete(Intervention).where(Intervention.id.in_(created_int_ids)))
            if created_task_ids:
                db.execute(delete(OnboardingTask).where(OnboardingTask.id.in_(created_task_ids)))
            if created_feedback_ids:
                db.execute(delete(FeedbackSurvey).where(FeedbackSurvey.id.in_(created_feedback_ids)))
            db.commit()
            if aarav_id:
                p = db.query(OnboardingProfile).filter_by(employee_id=aarav_id).first()
                if p:
                    evaluate_profile_nudges(db, p.id, actor_user_id=rahul_id, trigger="qa_cleanup")
        finally:
            db.close()

        if uploaded_file_to_delete and uploaded_file_to_delete.exists():
            try:
                uploaded_file_to_delete.unlink()
            except Exception:
                pass
        print("Phase 8 temporary QA rows and uploaded file restored cleanly.")


if __name__ == "__main__":
    main()
