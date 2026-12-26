from pydantic import BaseModel


class HealthCheckResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    phase: str
    database: str
    table_count: int
