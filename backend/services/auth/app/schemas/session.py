from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class RefreshRequest(BaseModel):
    refresh_token: str
    device_id: Optional[str] = None


class RefreshResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None
    device_id: Optional[str] = None


class LogoutAllResponse(BaseModel):
    status: str
    revoked_sessions_count: int


class MeResponse(BaseModel):
    supabase_user_id: UUID
    identities: list[dict] = []
    primary_method: Optional[str] = None
    is_guest: bool = False
    profile_status: Optional[str] = None
