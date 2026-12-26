from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    # Supports both standard corporate domains and local `.local` demo accounts
    email: str = Field(..., min_length=5, max_length=180, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=1, max_length=256)


class AuthenticatedUserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    designation: str
    department: str
    employee_progress_percent: int | None = None
    employee_phase: str | None = None
    managed_employees_count: int = 0


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthenticatedUserResponse


class LogoutResponse(BaseModel):
    status: str = "ok"
    message: str
