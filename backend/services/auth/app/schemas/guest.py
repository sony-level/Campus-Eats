from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class GuestStartRequest(BaseModel):
    device_id: Optional[str] = None
    device_platform: Optional[str] = None
    resume_action: Optional[dict[str, Any]] = None


class GuestStartResponse(BaseModel):
    guest_token: str
    guest_session_id: UUID
    expires_at: datetime
