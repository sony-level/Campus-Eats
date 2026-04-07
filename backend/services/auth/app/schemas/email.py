from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class EmailRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    guest_token: Optional[str] = None
    device_id: Optional[str] = None
    device_platform: Optional[str] = None


class EmailRegisterResponse(BaseModel):
    supabase_user_id: UUID
    email: str
    email_verification_required: bool = True
    profile_provisioned: bool = False
    resume_action: Optional[dict[str, Any]] = None


class EmailLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)
    guest_token: Optional[str] = None
    device_id: Optional[str] = None
    device_platform: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    reset_token: Optional[str] = None
    reset_code: Optional[str] = None
    new_password: str = Field(..., min_length=8)
