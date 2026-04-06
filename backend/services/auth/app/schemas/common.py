from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class StatusResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    detail: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    supabase_user_id: UUID
    is_new_user: bool = False
    profile_provisioned: bool = False
    resume_action: Optional[dict[str, Any]] = None
