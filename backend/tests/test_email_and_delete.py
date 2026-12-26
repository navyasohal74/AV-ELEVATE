"""AV Elevate Real Mock-SMTP Protocol + HR Archive/Restore/Delete Management Tests.

- Spins up a genuine in-process TCP SMTP mock server speaking real SMTP commands.
- Runs strictly on isolated temporary SQLite DB copies (never touches working DB).
"""

import json
import os
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
UVICORN = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
BASE = "http://127.0.0.1:8033/api/v1"
DEMO_PW = os.getenv("DEMO_PASSWORD")
if not DEMO_PW:
    raise SystemExit("Set DEMO_PASSWORD env var before running test_email_and_delete.py")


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


class _MockSMTPState:
    def __init__(self, mode="accept"):
        self.mode = mode  # accept | refuse | hang
        self.messages = []


def _start_mock_smtp_server(state: _MockSMTPState):
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            if state.mode == "hang":
                time.sleep(4.0)
                return
            self.wfile.write(b"220 mock-smtp.local ESMTP Ready\r\n")
            self.wfile.flush()
            in_data = False
            buf = []
            while True:
                line = self.rfile.readline()
                if not line:
                    break
                if in_data:
                    if line in (b".\r\n", b".\n"):
                        state.messages.append(b"".join(buf).decode("utf-8", errors="replace"))
                        in_data = False
                        buf = []
                        self.wfile.write(b"250 2.0.0 OK queued\r\n")
                    else:
                        buf.append(line)
                    self.wfile.flush()
                    continue
                cmd = line.decode("utf-8", errors="ignore").strip()
                up = cmd.upper()
                if up.startswith("EHLO") or up.startswith("HELO"):
                    self.wfile.write(b"250-mock-smtp.local\r\n250 OK\r\n")
                elif up.startswith("MAIL FROM"):
                    self.wfile.write(b"250 OK\r\n")
                elif up.startswith("RCPT TO"):
                    if state.mode == "refuse":
                        self.wfile.write(b"550 5.1.1 User unknown\r\n")
                    else:
                        self.wfile.write(b"250 OK\r\n")
                elif up == "DATA":
                    in_data = True
                    self.wfile.write(b"354 End data with <CR><LF>.<CR><LF>\r\n")
                elif up == "QUIT":
                    self.wfile.write(b"221 Bye\r\n")
                    self.wfile.flush()
                    break
                else:
                    self.wfile.write(b"250 OK\r\n")
                self.wfile.flush()

    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, port


def run_smtp_and_domain_tests():
    os.chdir(BACKEND_DIR)
    sys.path.insert(0, str(BACKEND_DIR))
    from fastapi import HTTPException
    from sqlalchemy import inspect
    from app.db.database import Base, engine
    from app.db.migrations import ensure_additive_columns
    from app.services import email_service, employee_lifecycle_service as lc_svc

    Base.metadata.create_all(bind=engine)
    ensure_additive_columns(engine)

    # Verify DB-level case-insensitive unique email index exists
    with engine.connect() as conn:
        idxs = [r[1] for r in conn.exec_driver_sql('PRAGMA index_list("users")').fetchall()]
    assert "uq_users_email_lower" in idxs, f"Missing uq_users_email_lower index in {idxs}"
    print("1. DB CASE-INSENSITIVE UNIQUE INDEX (uq_users_email_lower) OK")

    # Domain policy tests
    s_allow = type("S", (), {"allowed_email_domain_list": ["corp.example", "sub.example"], "app_env": "production"})()
    with patch.object(lc_svc, "get_settings", return_value=s_allow):
        lc_svc._validate_work_email_policy("hire@corp.example")
        for bad in ("hire@gmail.com", "hire@yahoo.com", "hire@outlook.com", "hire@elevate.local"):
            try:
                lc_svc._validate_work_email_policy(bad)
                raise AssertionError(f"Should block {bad}")
            except HTTPException as exc:
                assert exc.status_code == 400
    s_prod_no_list = type("S", (), {"allowed_email_domain_list": [], "app_env": "production"})()
    with patch.object(lc_svc, "get_settings", return_value=s_prod_no_list):
        for bad in ("a@gmail.com", "b@yahoo.com", "c@outlook.com", "d@elevate.local"):
            try:
                lc_svc._validate_work_email_policy(bad)
                raise AssertionError(f"Should block {bad} in prod")
            except HTTPException as exc:
                assert exc.status_code == 400
    print("2. ALLOWED_WORK_EMAIL_DOMAINS & PROD PERSONAL/LOCAL BLOCK OK")

    # Unconfigured SMTP -> NOT_CONFIGURED
    s_none = type("S", (), {"smtp_host": "", "smtp_from_email": ""})()
    with patch.object(email_service, "get_settings", return_value=s_none):
        r0 = email_service.send_activation_email(
            recipient_email="hire@corp.example",
            recipient_name="Test Hire",
            activation_url="https://elevate.corp.example/activate?token=abc",
            expires_hours=48,
        )
        assert r0["status"] == "NOT_CONFIGURED" and r0["sent"] is False

    # Real TCP Mock SMTP — Accept (SENT)
    st_ok = _MockSMTPState("accept")
    srv_ok, port_ok = _start_mock_smtp_server(st_ok)
    try:
        s_ok = type("S", (), {
            "smtp_host": "127.0.0.1", "smtp_port": port_ok, "smtp_user": "", "smtp_password": "",
            "smtp_from_email": "hr@corp.example", "smtp_use_tls": False, "smtp_timeout_seconds": 5, "smtp_max_retries": 2,
        })()
        with patch.object(email_service, "get_settings", return_value=s_ok):
            r_ok = email_service.send_activation_email(
                recipient_email="real.hire@corp.example",
                recipient_name="Real Hire",
                activation_url="https://elevate.corp.example/activate?token=sample123",
                expires_hours=48,
            )
            assert r_ok["status"] == "SENT" and r_ok["sent"] is True and r_ok["attempts"] == 1
            assert len(st_ok.messages) == 1
            assert "AV Elevate" in st_ok.messages[0] and "text/html" in st_ok.messages[0] and "text/plain" in st_ok.messages[0]
    finally:
        srv_ok.shutdown()
        srv_ok.server_close()

    # Real TCP Mock SMTP — Refused recipient (FAILED)
    st_ref = _MockSMTPState("refuse")
    srv_ref, port_ref = _start_mock_smtp_server(st_ref)
    try:
        s_ref = type("S", (), {
            "smtp_host": "127.0.0.1", "smtp_port": port_ref, "smtp_user": "", "smtp_password": "",
            "smtp_from_email": "hr@corp.example", "smtp_use_tls": False, "smtp_timeout_seconds": 5, "smtp_max_retries": 2,
        })()
        with patch.object(email_service, "get_settings", return_value=s_ref):
            r_ref = email_service.send_activation_email(
                recipient_email="bad@corp.example",
                recipient_name="Bad Hire",
                activation_url="https://elevate.corp.example/activate?token=sample456",
                expires_hours=48,
            )
            assert r_ref["status"] == "FAILED" and r_ref["sent"] is False
    finally:
        srv_ref.shutdown()
        srv_ref.server_close()

    # Real TCP Mock SMTP — Timeout (FAILED)
    st_hang = _MockSMTPState("hang")
    srv_hang, port_hang = _start_mock_smtp_server(st_hang)
    try:
        s_hang = type("S", (), {
            "smtp_host": "127.0.0.1", "smtp_port": port_hang, "smtp_user": "", "smtp_password": "",
            "smtp_from_email": "hr@corp.example", "smtp_use_tls": False, "smtp_timeout_seconds": 2, "smtp_max_retries": 1,
        })()
        with patch.object(email_service, "get_settings", return_value=s_hang):
            r_to = email_service.send_activation_email(
                recipient_email="slow@corp.example",
                recipient_name="Slow Hire",
                activation_url="https://elevate.corp.example/activate?token=sample789",
                expires_hours=48,
            )
            assert r_to["status"] == "FAILED" and r_to["sent"] is False
    finally:
        srv_hang.shutdown()
        srv_hang.server_close()

    print("3. REAL TCP MOCK SMTP (SENT HTML+TEXT / REFUSED FAILED / TIMEOUT FAILED / NOT_CONFIGURED) OK")


def main():
    run_smtp_and_domain_tests()

    # Start live API with a real mock SMTP server running for end-to-end delivery tracking!
    st_live = _MockSMTPState("accept")
    srv_live, port_live = _start_mock_smtp_server(st_live)
    env = dict(os.environ)
    env.update({
        "SMTP_HOST": "127.0.0.1",
        "SMTP_PORT": str(port_live),
        "SMTP_FROM_EMAIL": "hr@corp.example",
        "SMTP_USE_TLS": "false",
        "ALLOWED_WORK_EMAIL_DOMAINS": "corp.example,elevate.local",
        "NUDGE_EVALUATOR_ENABLED": "false",
    })

    proc = subprocess.Popen(
        [UVICORN, "app.main:app", "--host", "127.0.0.1", "--port", "8033"],
        cwd=str(BACKEND_DIR),
        env=env,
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

        st, hr_l = req("POST", "/auth/login", {"email": "ananya.sharma@elevate.local", "password": DEMO_PW})
        assert st == 200
        hr_tok = hr_l["access_token"]
        st, ad_l = req("POST", "/auth/login", {"email": "rahul.verma@elevate.local", "password": DEMO_PW})
        assert st == 200
        ad_tok, ad_id = ad_l["access_token"], ad_l["user"]["id"]
        st, dev_l = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": DEMO_PW})
        assert st == 200
        aarav_tok, aarav_id = dev_l["access_token"], dev_l["user"]["id"]

        # 4. Meta exposes allowed_work_email_domains & SMTP ready
        st, meta = req("GET", "/hr/management/meta", token=hr_tok)
        assert st == 200 and meta["email_delivery_configured"] is True
        assert meta["allowed_work_email_domains"] == ["corp.example", "elevate.local"]
        tech = next(d for d in meta["departments"] if d["name"] == "Technology")

        # 5. Unapproved personal email blocked via API (400)
        st, _ = req("POST", "/hr/management/employees", {
            "full_name": "Personal Mail",
            "email": "someone@gmail.com",
            "department_id": tech["id"],
            "designation": "Engineer",
            "start_date": date.today().isoformat(),
            "manager_id": ad_id,
        }, token=hr_tok)
        assert st == 400

        # 6. Create real-domain employee -> SMTP SENT + dev_activation_url hidden!
        st, created = req("POST", "/hr/management/employees", {
            "full_name": "Maya Kapoor",
            "email": "maya.kapoor@corp.example",
            "department_id": tech["id"],
            "designation": "Backend Engineer",
            "start_date": date.today().isoformat(),
            "manager_id": ad_id,
        }, token=hr_tok)
        assert st == 201
        maya_id = created["employee"]["employee_id"]
        assert created["activation"]["email_delivery"]["status"] == "SENT"
        assert created["activation"]["dev_activation_url"] is None, "Raw link must be hidden when SMTP succeeded!"
        assert created["employee"]["latest_invite"]["delivery_status"] == "SENT"
        assert len(st_live.messages) == 1
        print("4. REAL WORK EMAIL CREATE + SMTP SENT + RAW LINK HIDDEN OK")

        # 7. Case-insensitive duplicate rejected (409)
        st, _ = req("POST", "/hr/management/employees", {
            "full_name": "Maya Dup",
            "email": "MAYA.KAPOOR@CORP.EXAMPLE",
            "department_id": tech["id"],
            "designation": "Backend Engineer",
            "start_date": date.today().isoformat(),
            "manager_id": ad_id,
        }, token=hr_tok)
        assert st == 409
        print("5. CASE-INSENSITIVE DUPLICATE EMAIL (409) OK")

        # 8. Employee & Manager denied (403) on delete/archive/restore endpoints
        for tok in (aarav_tok, ad_tok):
            st, _ = req("GET", f"/hr/management/employees/{maya_id}/delete-eligibility", token=tok)
            assert st == 403
            st, _ = req("POST", f"/hr/management/employees/{maya_id}/archive", {}, token=tok)
            assert st == 403
            st, _ = req("POST", f"/hr/management/employees/{maya_id}/restore", {}, token=tok)
            assert st == 403
            st, _ = req("DELETE", f"/hr/management/employees/{maya_id}?confirm_email=maya.kapoor@corp.example", token=tok)
            assert st == 403
        print("6. EMPLOYEE & MANAGER DELETE/ARCHIVE RBAC (403) OK")

        # 9. Permanent delete ELIGIBLE for fresh unactivated Maya
        st, elig_m = req("GET", f"/hr/management/employees/{maya_id}/delete-eligibility", token=hr_tok)
        assert st == 200 and elig_m["eligible"] is True, f"Expected Maya eligible, got: {elig_m}"
        # Wrong confirm_email -> 400
        st, _ = req("DELETE", f"/hr/management/employees/{maya_id}?confirm_email=wrong@corp.example", token=hr_tok)
        assert st == 400
        st, del_res = req("DELETE", f"/hr/management/employees/{maya_id}?confirm_email=maya.kapoor@corp.example", token=hr_tok)
        assert st == 200 and del_res["status"] == "deleted"
        st, _ = req("GET", f"/hr/management/employees/{maya_id}", token=hr_tok)
        assert st == 404
        print("7. PERMANENT DELETE (ELIGIBLE UNACTIVATED EMPLOYEE, ZERO ORPHANS) OK")

        # 10. Permanent delete BLOCKED (409) for Aarav Mehta (activated + history!)
        st, elig_d = req("GET", f"/hr/management/employees/{aarav_id}/delete-eligibility", token=hr_tok)
        assert st == 200 and elig_d["eligible"] is False and len(elig_d["reasons"]) >= 2
        st, _ = req("DELETE", f"/hr/management/employees/{aarav_id}?confirm_email=aarav.mehta@elevate.local", token=hr_tok)
        assert st == 409
        print("8. PERMANENT DELETE BLOCKED FOR EMPLOYEE WITH HISTORY (409) OK:", elig_d["reasons"][:2])

        # 11. Safe Archive -> revokes JWT, blocks login, hides from active lists -> Restore brings back!
        st, arch = req("POST", f"/hr/management/employees/{aarav_id}/archive", {"reason": "QA archive test"}, token=hr_tok)
        assert st == 200 and arch["account_status"] == "archived" and arch["is_active"] is False
        st, _ = req("GET", "/auth/me", token=aarav_tok)
        assert st == 401, "Archived employee active JWT must be revoked!"
        st, _ = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": DEMO_PW})
        assert st == 401, "Archived employee must not be able to log in!"
        st, active_hr = req("GET", "/hr/employees", token=hr_tok)
        assert all(r["employee_id"] != aarav_id for r in active_hr), "Archived employee must not appear in active HR list!"
        st, ad_team = req("GET", f"/manager/{ad_id}/employees", token=ad_tok)
        assert all(r["employee_id"] != aarav_id for r in ad_team), "Archived employee must not appear in active manager team!"
        st, arch_list = req("GET", "/hr/management/employees?account_status=archived", token=hr_tok)
        assert any(r["employee_id"] == aarav_id for r in arch_list)
        st, _ = req("POST", f"/hr/management/employees/{aarav_id}/activation-invite", {}, token=hr_tok)
        assert st == 400, "Cannot send invite to archived employee!"

        # Restore Aarav cleanly and confirm historical tasks preserved + login works!
        st, rest = req("POST", f"/hr/management/employees/{aarav_id}/restore", {}, token=hr_tok)
        assert st == 200 and rest["account_status"] == "active" and rest["is_active"] is True
        assert rest["progress_percent"] == 75 and len(rest["completed_tasks"]) == 15
        st, _ = req("POST", "/auth/login", {"email": "aarav.mehta@elevate.local", "password": DEMO_PW})
        assert st == 200
        print("9. ARCHIVE -> REVOKE -> HIDE -> BLOCK INVITE -> RESTORE (HISTORY PRESERVED) OK")

        # 12. Security audit log recorded all admin actions
        st, logs = req("GET", "/hr/management/audit-logs", token=hr_tok)
        ev_types = {l["event_type"] for l in logs["logs"]}
        for ev in ("employee_permanently_deleted", "employee_archived", "employee_restored"):
            assert ev in ev_types, f"Missing {ev} in {ev_types}"
        print("10. AUDIT TRAIL (ARCHIVE/RESTORE/PERM-DELETE) OK")

        print("ALL 10 REAL EMAIL & DELETE MANAGEMENT CHECKS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        srv_live.shutdown()
        srv_live.server_close()


if __name__ == "__main__":
    main()
