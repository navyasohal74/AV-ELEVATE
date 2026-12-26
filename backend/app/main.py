from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.db.database import Base, engine
from app.db.migrations import ensure_additive_columns
from app.services.nudge_scheduler import scheduler
import app.models  # noqa: F401 - register all ORM tables before create_all

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure SQLite schema, additive columns, and single-instance nudge scheduler."""
    Base.metadata.create_all(bind=engine)
    ensure_additive_columns(engine)
    if settings.nudge_evaluator_enabled:
        await scheduler.start()
    try:
        yield
    finally:
        await scheduler.stop()


app = FastAPI(
    title=settings.app_name,
    description="AI-native employee onboarding and experience intelligence platform.",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    return {
        "product": "NEXORA 90",
        "tagline": "Understand People. Detect Friction. Enable Growth.",
        "phase": "Phase 2 — New Joiner Onboarding Experience",
        "docs": "/docs",
    }
