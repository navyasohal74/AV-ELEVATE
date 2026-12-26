"""Controlled single-instance periodic evaluator for Smart Nudges (Phase 6).

Prevents duplicate background evaluators using an asyncio.Lock + task guard.
Started/stopped cleanly via FastAPI lifespan and HR-only control APIs.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from app.core.config import get_settings
from app.db.database import SessionLocal
from app.services.nudge_engine import evaluate_all_nudges

logger = logging.getLogger("avelevate.scheduler")


class NudgeScheduler:
    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._lock = asyncio.Lock()
        self._running = False
        self.last_run_at: str | None = None
        self.last_result: dict[str, Any] | None = None

    def status(self) -> dict[str, Any]:
        settings = get_settings()
        return {
            "enabled_in_config": settings.nudge_evaluator_enabled,
            "running": self._running,
            "interval_seconds": settings.nudge_evaluator_interval_seconds,
            "last_run_at": self.last_run_at,
            "last_result": self.last_result,
        }

    async def _loop(self) -> None:
        interval = max(60, get_settings().nudge_evaluator_interval_seconds)
        while self._running:
            try:
                async with self._lock:
                    db = SessionLocal()
                    try:
                        res = evaluate_all_nudges(db, trigger="scheduled")
                        self.last_run_at = datetime.now(timezone.utc).isoformat()
                        self.last_result = res
                    finally:
                        db.close()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("nudge.scheduler_error error_type=%s", type(exc).__name__)
            try:
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break

    async def start(self) -> dict[str, Any]:
        if self._running and self._task and not self._task.done():
            return self.status()
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("nudge.scheduler_started interval=%ss", get_settings().nudge_evaluator_interval_seconds)
        return self.status()

    async def stop(self) -> dict[str, Any]:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        logger.info("nudge.scheduler_stopped")
        return self.status()


scheduler = NudgeScheduler()
