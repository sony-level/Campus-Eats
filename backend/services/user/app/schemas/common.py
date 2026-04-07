import re
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, field_validator

USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,30}$")


def normalize_username(value: str) -> str:
    """Normalize username: lowercase, strip whitespace."""
    return value.strip().lower()


def validate_username_format(value: str) -> str:
    """Validate username format after normalization."""
    normalized = normalize_username(value)
    if not USERNAME_PATTERN.match(normalized):
        raise ValueError(
            "Username must be 3-30 characters, lowercase alphanumeric and underscores only"
        )
    return normalized


class TimestampSchema(BaseModel):
    created_at: datetime
    updated_at: datetime


class ErrorResponse(BaseModel):
    detail: str
