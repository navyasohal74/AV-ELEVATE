"""Lightweight, idempotent additive SQLite column migration helper.

Preserves all existing Phase 1 database rows while ensuring new Phase 2
columns exist on pre-existing tables without dropping or recreating the DB.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


ADDITIVE_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "users": [
        ("account_status", "VARCHAR(30) NOT NULL DEFAULT 'active'"),
        ("created_by_id", "INTEGER"),
        ("activated_at", "DATETIME"),
        ("archived_at", "DATETIME"),
        ("archived_by_id", "INTEGER"),
        ("archive_reason", "TEXT"),
        ("token_version", "INTEGER NOT NULL DEFAULT 1"),
    ],
    "activation_tokens": [
        ("delivery_status", "VARCHAR(30) NOT NULL DEFAULT 'NOT_CONFIGURED'"),
        ("delivery_attempts", "INTEGER NOT NULL DEFAULT 0"),
        ("delivery_error", "TEXT"),
        ("last_delivery_at", "DATETIME"),
        ("sent_at", "DATETIME"),
    ],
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
    "interventions": [
        ("category", "VARCHAR(60) NOT NULL DEFAULT 'manager'"),
        ("intervention_type", "VARCHAR(80) NOT NULL DEFAULT 'schedule_checkin'"),
        ("priority", "VARCHAR(20) NOT NULL DEFAULT 'medium'"),
        ("evidence_json", "TEXT"),
        ("root_cause_hypothesis", "TEXT"),
        ("expected_outcome", "TEXT"),
        ("triggering_nudge_ids_json", "TEXT"),
        ("idempotency_key", "VARCHAR(160)"),
        ("ai_generated", "BOOLEAN NOT NULL DEFAULT 0"),
        ("execution_status", "VARCHAR(40) NOT NULL DEFAULT 'pending'"),
        ("execution_result_json", "TEXT"),
        ("modification_notes", "TEXT"),
        ("progress_at_creation", "INTEGER"),
        ("resolved_at", "DATETIME"),
    ],
    "onboarding_memory_themes": [
        ("source_category", "VARCHAR(60) NOT NULL DEFAULT 'nudges'"),
        ("pattern_type", "VARCHAR(40) NOT NULL DEFAULT 'verified_recurring'"),
        ("aggregation_period", "VARCHAR(40) NOT NULL DEFAULT 'current_cohort'"),
        ("confidence_level", "VARCHAR(20) NOT NULL DEFAULT 'medium'"),
        ("suppressed_small_cohort", "BOOLEAN NOT NULL DEFAULT 0"),
        ("evidence_json", "TEXT"),
        ("created_at", "DATETIME"),
    ],
}


def _normalize_column_type(col_def: str, dialect_name: str) -> str:
    """Map SQLite-oriented column DDL to PostgreSQL-compatible types/defaults when needed."""
    if dialect_name == "postgresql":
        return (
            col_def.replace("DATETIME", "TIMESTAMP WITH TIME ZONE")
            .replace("BOOLEAN NOT NULL DEFAULT 1", "BOOLEAN NOT NULL DEFAULT TRUE")
            .replace("BOOLEAN NOT NULL DEFAULT 0", "BOOLEAN NOT NULL DEFAULT FALSE")
        )
    return col_def


def ensure_additive_columns(engine: Engine) -> list[str]:
    """Add any missing columns defined above to an existing SQLite or PostgreSQL database."""
    inspector = inspect(engine)
    dialect_name = engine.dialect.name
    existing_tables = set(inspector.get_table_names())
    added: list[str] = []

    with engine.begin() as conn:
        for table_name, columns in ADDITIVE_COLUMNS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    ddl_def = _normalize_column_type(col_def, dialect_name)
                    conn.execute(
                        text(f'ALTER TABLE "{table_name}" ADD COLUMN "{col_name}" {ddl_def}')
                    )
                    added.append(f"{table_name}.{col_name}")

        # Enforce case-insensitive unique email index at DB level (SQLite & PostgreSQL compatible)
        if "users" in existing_tables:
            conn.execute(
                text('CREATE UNIQUE INDEX IF NOT EXISTS "uq_users_email_lower" ON "users" (lower("email"))')
            )

        # Widen legacy copilot_messages.cited_policy_ids from VARCHAR(255) to TEXT on PostgreSQL (metadata-only, preserves all data)
        if dialect_name == "postgresql" and "copilot_messages" in existing_tables:
            msg_cols = {col["name"]: col for col in inspector.get_columns("copilot_messages")}
            cited_col = msg_cols.get("cited_policy_ids")
            if cited_col is not None and getattr(cited_col["type"], "length", None) is not None:
                conn.execute(
                    text('ALTER TABLE "copilot_messages" ALTER COLUMN "cited_policy_ids" TYPE TEXT')
                )
                added.append("copilot_messages.cited_policy_ids->TEXT")

    return added
