from typing import Optional

from pydantic import BaseModel


class GoogleStartRequest(BaseModel):
    redirect_to: str
    guest_token: Optional[str] = None


class GoogleStartResponse(BaseModel):
    provider: str = "google"
    auth_url: str
    state: Optional[str] = None


class GoogleExchangeRequest(BaseModel):
    auth_code: str
    code_verifier: Optional[str] = None
    guest_token: Optional[str] = None
    device_id: Optional[str] = None
    device_platform: Optional[str] = None
