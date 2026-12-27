"""Regression tests for copilot_messages.cited_policy_ids TEXT migration & CORS headers on 500.

Runs entirely against an isolated temporary SQLite database with mocked Gemini/RAG calls.
"""

import json
import os
import shutil
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from sqlalchemy import String, Text, select
from starlette.testclient import TestClient

tmp_dir = Path(tempfile.mkdtemp(prefix="avelevate_cit_cors_"))
tmp_db = tmp_dir / "cit_cors.db"
os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.as_posix()}"
os.environ["APP_ENV"] = "production"
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = "test-prod-secret-key-0123456789abcdef0123456789abcdef"
os.environ["DEMO_PASSWORD"] = "CitCorsTemp!123"
os.environ["NUDGE_EVALUATOR_ENABLED"] = "false"
os.environ["CORS_ORIGINS"] = "https://av-elevate.vercel.app"

from app import main as app_main
from app.db.database import SessionLocal
from app.db.migrations import ensure_additive_columns
from app.db.provision_demo_users import provision_demo_passwords
from app.db.seed import seed_database
from app.db.seed_phase2 import seed_phase2
from app.db.seed_phase3 import seed_phase3
from app.models import CopilotConversation, CopilotMessage, User
from app.services import copilot_service


def main() -> None:
    try:
        seed_database()
        seed_phase2()
        seed_phase3()
        provision_demo_passwords("CitCorsTemp!123")

        # 1. ORM column type must be unbounded Text (never String(255))
        col_type = CopilotMessage.__table__.c.cited_policy_ids.type
        assert isinstance(col_type, Text), f"Expected Text, got {col_type!r}"
        assert getattr(col_type, "length", None) is None
        print("1. ORM MODEL TYPE OK (Text, unbounded)")

        # 2. Persist & retrieve long citation JSON (> 1,500 chars) + preserve legacy short/empty rows
        long_chunks = [
            {
                "doc_name": f"AV Elevate Enterprise Policy Handbook Volume {i}",
                "section": f"Section {i}.2 — Extended Eligibility, Approvals & Compliance Rules",
                "source_path": f"knowledge_base/enterprise_policy_volume_{i}.md",
                "category": "compliance_and_governance",
                "score": round(0.95 - i * 0.03, 3),
                "text": "Approved policy guidance chunk for regression testing.",
            }
            for i in range(1, 8)
        ]
        expected_citations = [
            {k: c[k] for k in ("doc_name", "section", "source_path", "category", "score")}
            for c in long_chunks
        ]
        serialized = json.dumps(expected_citations)
        assert len(serialized) > 1500, f"Expected >1500 chars, got {len(serialized)}"

        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == "aarav.mehta@elevate.local"))
            assert user is not None

            # Pre-seed an existing conversation with null/empty legacy citations
            legacy_conv = CopilotConversation(user_id=user.id, role_scope="employee", title="Legacy chat")
            db.add(legacy_conv)
            db.flush()
            db.add(CopilotMessage(conversation_id=legacy_conv.id, sender="user", content="Hi"))
            db.add(
                CopilotMessage(
                    conversation_id=legacy_conv.id,
                    sender="assistant",
                    content="Hello!",
                    cited_policy_ids="[]",
                )
            )
            db.commit()
            legacy_loaded = copilot_service.get_conversation_messages(db, user, legacy_conv.id)
            assert legacy_loaded["messages"][1]["citations"] == []

            with (
                patch.object(copilot_service, "retrieve_relevant_chunks", return_value=(long_chunks, True)),
                patch.object(
                    copilot_service,
                    "generate_grounded_response",
                    return_value={"text": "Grounded answer with many citations.", "model": "mock-model", "latency_ms": 12},
                ),
            ):
                res = copilot_service.ask_copilot(
                    db,
                    user,
                    "Explain all compliance and eligibility rules across handbooks.",
                    requested_scope="employee",
                )
            assert res["citations"] == expected_citations

            loaded = copilot_service.get_conversation_messages(db, user, res["conversation_id"])
            asst_msg = next(m for m in loaded["messages"] if m["sender"] == "assistant")
            assert asst_msg["citations"] == expected_citations
            assert len(json.dumps(asst_msg["citations"])) > 1500

        print(f"2. LONG CITATION PERSISTENCE & RETRIEVAL OK ({len(serialized)} chars round-tripped)")

        # 3. Verify PostgreSQL migration widens VARCHAR(255) -> TEXT and is idempotent when already TEXT
        def _run_mock_pg(col_type_obj):
            fake_conn = MagicMock()
            fake_engine = MagicMock()
            fake_engine.dialect.name = "postgresql"
            fake_engine.begin.return_value.__enter__.return_value = fake_conn
            fake_inspector = MagicMock()
            fake_inspector.get_table_names.return_value = ["users", "copilot_messages"]
            fake_inspector.get_columns.return_value = [
                {"name": "id", "type": String(20)},
                {"name": "cited_policy_ids", "type": col_type_obj},
            ]
            with patch("app.db.migrations.inspect", return_value=fake_inspector):
                added = ensure_additive_columns(fake_engine)
            stmts = [str(call.args[0]) for call in fake_conn.execute.call_args_list]
            return added, stmts

        added_widen, stmts_widen = _run_mock_pg(String(length=255))
        assert "copilot_messages.cited_policy_ids->TEXT" in added_widen, added_widen
        assert any('ALTER TABLE "copilot_messages" ALTER COLUMN "cited_policy_ids" TYPE TEXT' in s for s in stmts_widen), stmts_widen

        added_noop, stmts_noop = _run_mock_pg(Text())
        assert "copilot_messages.cited_policy_ids->TEXT" not in added_noop, added_noop
        assert not any("ALTER COLUMN" in s for s in stmts_noop), stmts_noop
        print("3. POSTGRESQL MIGRATION (VARCHAR(255)->TEXT & IDEMPOTENT NO-OP) OK")

        # 4. Verify unhandled 500 responses emit CORS headers ONLY for allowlisted origins
        def _boom():
            raise RuntimeError("simulated unexpected database failure")

        app_main.app.add_api_route("/api/v1/_test_boom_500", _boom, methods=["GET"])
        client = TestClient(app_main.app, raise_server_exceptions=False)

        r_ok = client.get("/api/v1/_test_boom_500", headers={"Origin": "https://av-elevate.vercel.app"})
        assert r_ok.status_code == 500
        assert r_ok.headers.get("access-control-allow-origin") == "https://av-elevate.vercel.app", dict(r_ok.headers)
        assert r_ok.headers.get("access-control-allow-credentials") == "true"
        assert "simulated unexpected" not in r_ok.text
        assert r_ok.json() == {"detail": "An internal server error occurred."}

        r_bad = client.get("/api/v1/_test_boom_500", headers={"Origin": "https://evil.example.com"})
        assert r_bad.status_code == 500
        assert "access-control-allow-origin" not in r_bad.headers
        print("4. HTTP 500 CORS HEADERS (ALLOWLISTED OK, DISALLOWED BLOCKED, NO LEAK) OK")

        print("\nALL COPILOT CITATION & 500 CORS REGRESSION TESTS PASSED!")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
