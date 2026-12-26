from pydantic import BaseModel, Field


class CopilotChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)
    scope: str | None = Field(default=None, pattern="^(employee|manager|hr)$")
    conversation_id: int | None = None
