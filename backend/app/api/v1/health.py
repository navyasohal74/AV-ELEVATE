from fastapi import APIRouter, Depends
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import get_db
from app.schemas.health import HealthCheckResponse

router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthCheckResponse)
def health_check(db: Session = Depends(get_db)) -> HealthCheckResponse:
    """Verify API availability, SQLite connectivity, and initialized tables."""
    settings = get_settings()
    db.execute(text("SELECT 1"))
    tables = inspect(db.get_bind()).get_table_names()

    return HealthCheckResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.app_env,
        phase="phase-3-manager-hr-dashboards",
        database="sqlite",
        table_count=len(tables),
    )
