from typing import Optional

from pydantic import BaseModel, Field


class PhoneStartRequest(BaseModel):
    phone_number: str = Field(..., min_length=8, max_length=16)
    guest_token: Optional[str] = None
    device_id: Optional[str] = None


class PhoneStartResponse(BaseModel):
    status: str
    channel: str = "sms"
    masked_destination: str
    retry_after_seconds: int = 60


class PhoneVerifyRequest(BaseModel):
    phone_number: str = Field(..., min_length=8, max_length=16)
    otp_code: str = Field(..., min_length=6, max_length=6)
    guest_token: Optional[str] = None
    device_id: Optional[str] = None
    device_platform: Optional[str] = None


class PhoneResendRequest(BaseModel):
    phone_number: str = Field(..., min_length=8, max_length=16)


class PhoneResendResponse(BaseModel):
    status: str
    retry_after_seconds: int = 60
