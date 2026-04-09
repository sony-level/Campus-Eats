from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class PublicProfileResponse(BaseModel):
    """Public-safe view of a user profile. Does not expose internal fields."""
    id: UUID
    username: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    campus_name: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
