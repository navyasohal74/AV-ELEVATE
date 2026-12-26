from pydantic import BaseModel, Field


class ProposeInterventionRequest(BaseModel):
    nudge_id: int
    use_gemini: bool = True


class InterventionDecisionV2Request(BaseModel):
    action: str = Field(..., pattern="^(approve|reject|request_changes|execute|resolve)$")
    note: str | None = Field(default=None, max_length=1200)
    owner_user_id: int | None = None


class MemoryRefreshRequest(BaseModel):
    use_gemini: bool = False
