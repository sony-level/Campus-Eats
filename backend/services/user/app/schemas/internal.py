from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from .me import ProfileResponse


class ProvisionRequest(BaseModel):
    auth_user_id: UUID
    login_method: str = Field(..., max_length=50)
    email: Optional[str] = None
    phone_number: Optional[str] = None
    display_name_hint: Optional[str] = Field(None, max_length=100)
    avatar_url_hint: Optional[str] = Field(None, max_length=500)


class ProvisionResponse(BaseModel):
    profile: ProfileResponse
    created: bool  # True if newly created, False if already existed


class InternalProfileResponse(ProfileResponse):
    """Internal representation — same as full profile for now, extensible later."""
    pass
