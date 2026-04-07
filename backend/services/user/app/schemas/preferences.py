from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class PreferencesResponse(BaseModel):
    id: UUID
    user_id: UUID
    preferred_language: Optional[str] = None
    notifications_enabled: bool = True
    location_sharing_enabled: bool = False
    favorite_food_tags: Optional[list[str]] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PreferencesUpsertRequest(BaseModel):
    preferred_language: Optional[str] = Field(None, max_length=10)
    notifications_enabled: bool = True
    location_sharing_enabled: bool = False
    favorite_food_tags: Optional[list[str]] = None

    @field_validator("favorite_food_tags")
    @classmethod
    def validate_food_tags(cls, v):
        if v is not None:
            if len(v) > 50:
                raise ValueError("Maximum 50 food tags allowed")
            for tag in v:
                if not isinstance(tag, str) or len(tag) > 50:
                    raise ValueError("Each food tag must be a string of max 50 characters")
        return v
