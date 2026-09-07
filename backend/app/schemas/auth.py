import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.config import settings
from app.models.enums import UserRole


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)  # length validated in field_validator against settings
    full_name: str = Field(min_length=2, max_length=255)
    role: UserRole = UserRole.STUDENT

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < settings.MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {settings.MIN_PASSWORD_LENGTH} characters long")
        return v

    @field_validator("role")
    @classmethod
    def only_student_self_registers(cls, v: UserRole) -> UserRole:
        # Public registration is intentionally restricted to STUDENT.
        # EXAMINER/ADMIN accounts must be provisioned by an existing admin
        # (see the /users/{id}/role endpoint added in a later phase).
        if v != UserRole.STUDENT:
            raise ValueError("Self-registration is only permitted for the STUDENT role")
        return v


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
