"""Lightweight, idempotent additive SQLite column migration helper.

Preserves all existing Phase 1 database rows while ensuring new Phase 2
columns exist on pre-existing tables without dropping or recreating the DB.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


ADDITIVE_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "onboarding_tasks": [
        ("employee_editable", "BOOLEAN NOT NULL DEFAULT 1"),
        ("why_it_matters", "TEXT"),
        ("depends_on_task_id", "INTEGER"),
        ("sort_order", "INTEGER NOT NULL DEFAULT 0"),
    ],
    "onboarding_documents": [
        ("description", "TEXT"),
        ("is_required", "BOOLEAN NOT NULL DEFAULT 1"),
        ("original_filename", "VARCHAR(255)"),
        ("stored_filename", "VARCHAR(255)"),
        ("content_type", "VARCHAR(120)"),
        ("file_size_bytes", "INTEGER"),
        ("submitted_at", "DATETIME"),
    ],
    "goals": [
        ("goal_type", "VARCHAR(40) NOT NULL DEFAULT 'personal_goal'"),
        ("self_reflection", "TEXT"),
        ("discussion_notes", "TEXT"),
        ("employee_editable", "BOOLEAN NOT NULL DEFAULT 1"),
    ],
    "policy_resources": [
        ("resource_type", "VARCHAR(40) NOT NULL DEFAULT 'policy'"),
        ("role_scope", "VARCHAR(120)"),
        ("duration_minutes", "INTEGER NOT NULL DEFAULT 15"),
        ("is_mandatory", "BOOLEAN NOT NULL DEFAULT 0"),
        ("knowledge_check_question", "TEXT"),
        ("knowledge_check_options", "TEXT"),
        ("knowledge_check_answer", "INTEGER"),
    ],
    "feedback_surveys": [
        ("feedback_type", "VARCHAR(40) NOT NULL DEFAULT 'general'"),
        ("responses_json", "TEXT"),
    ],
    "smart_nudges": [
        ("rule_id", "VARCHAR(60)"),
        ("dedupe_key", "VARCHAR(160)"),
        ("evidence_json", "TEXT"),
        ("recommended_action", "TEXT"),
        ("acknowledged_by_id", "INTEGER"),
        ("acknowledged_at", "DATETIME"),
        ("resolved_by_id", "INTEGER"),
        ("escalated_at", "DATETIME"),
        ("escalation_reason", "TEXT"),
        ("last_evaluated_at", "DATETIME"),
        ("updated_at", "DATETIME"),
    ],
}


def ensure_additive_columns(engine: Engine) -> list[str]:
    """Add any missing columns defined above to an existing SQLite database."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    added: list[str] = []

    with engine.begin() as conn:
        for table_name, columns in ADDITIVE_COLUMNS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(
                        text(f'ALTER TABLE "{table_name}" ADD COLUMN "{col_name}" {col_def}')
                    )
                    added.append(f"{table_name}.{col_name}")

    return added
