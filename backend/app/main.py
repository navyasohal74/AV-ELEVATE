import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.db.database import Base, engine
from app.db.migrations import ensure_additive_columns
from app.services.nudge_scheduler import scheduler
import app.models  # noqa: F401 - register all ORM tables before create_all

logger = logging.getLogger("avelevate.app")
settings = get_settings()
_is_prod = settings.app_env.lower() == "production"


def _validate_production_config() -> None:
    """Fail fast in production when SECRET_KEY is missing, a placeholder, or too short."""
    key = (settings.secret_key or "").strip()
    if _is_prod and (
        len(key) < 32
        or key.startswith(("dev-only", "replace-with", "changeme"))
    ):
        raise RuntimeError(
            "Invalid SECRET_KEY for APP_ENV=production. Generate a strong 48+ byte secret with: "
            "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Validate production config, ensure schema/additive columns, and manage nudge scheduler."""
    _validate_production_config()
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
    version="1.0.0",
    debug=bool(settings.debug and not _is_prod),
    docs_url=None if (_is_prod and not settings.debug) else "/docs",
    redoc_url=None if (_is_prod and not settings.debug) else "/redoc",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Never leak internal stack traces or secrets in unexpected 500 responses.

    Echo exact allowlisted CORS headers because ServerErrorMiddleware runs outside CORSMiddleware.
    """
    logger.error("unhandled_error path=%s error_type=%s", request.url.path, type(exc).__name__)
    headers: dict[str, str] = {}
    origin = request.headers.get("origin")
    if origin and origin in settings.cors_origin_list:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
        headers["Vary"] = "Origin"
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
        headers=headers,
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    return {
        "product": "AV Elevate",
        "company": "AceVector",
        "attribution": "by AceVector",
        "tagline": "Intelligent Onboarding. Meaningful Growth.",
        "version": "1.0.0",
        "docs": "/docs" if not (_is_prod and not settings.debug) else "disabled",
    }
