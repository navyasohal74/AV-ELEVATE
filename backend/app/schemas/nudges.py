from pydantic import BaseModel, Field


class NudgeActionRequest(BaseModel):
    status: str = Field(
        ...,
        pattern="^(acknowledged|in_progress|escalated|resolved|dismissed)$",
    )
    note: str | None = Field(default=None, max_length=800)


class SchedulerControlRequest(BaseModel):
    action: str = Field(..., pattern="^(start|stop)$")
