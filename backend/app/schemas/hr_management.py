"""Pydantic schemas for HR Employee Lifecycle Management & Account Activation."""

from datetime import date, datetime
from pydantic import BaseModel, Field


class DepartmentOption(BaseModel):
    id: int
    name: str


class PersonOption(BaseModel):
    id: int
    full_name: str
    email: str
    designation: str
    department: str
    role: str


class ManagementMetaResponse(BaseModel):
    departments: list[DepartmentOption]
    managers: list[PersonOption]
    buddies: list[PersonOption]
    email_delivery_configured: bool
    environment: str
    allowed_work_email_domains: list[str] = Field(default_factory=list)


class CreateEmployeeRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=180, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    department_id: int
    designation: str = Field(..., min_length=2, max_length=120)
    start_date: date
    manager_id: int
    buddy_id: int | None = None


class UpdateEmployeeRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    designation: str | None = Field(default=None, min_length=2, max_length=120)
    department_id: int | None = None
    start_date: date | None = None
    manager_id: int | None = None
    buddy_id: int | None = None
    is_active: bool | None = None


class ActivateAccountRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)


class ActivationVerifyResponse(BaseModel):
    valid: bool
    employee_name: str | None = None
    email: str | None = None
    designation: str | None = None
    department: str | None = None
    expires_at: datetime | None = None
    message: str


class ActivationCompleteResponse(BaseModel):
    status: str
    message: str
    email: str


class PasswordResetRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=180, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=256)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)


class ArchiveEmployeeRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)
