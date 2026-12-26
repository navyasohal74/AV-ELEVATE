"""Append-only security & HR lifecycle audit log helper."""

import json
from typing import Any
from sqlalchemy.orm import Session

from app.models import SecurityAuditLog


def record_security_event(
    db: Session,
    *,
    event_type: str,
    actor_user_id: int | None = None,
    actor_role: str = "system",
    target_user_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Record a sensitive auth or HR lifecycle event without secrets or tokens."""
    db.add(
        SecurityAuditLog(
            event_type=event_type,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            target_user_id=target_user_id,
            details_json=json.dumps(details) if details else None,
        )
    )
