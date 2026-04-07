from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from ...schemas.common import TokenResponse
from ...schemas.phone import (
    PhoneResendRequest,
    PhoneResendResponse,
    PhoneStartRequest,
    PhoneStartResponse,
    PhoneVerifyRequest,
)
from ...services.phone_auth_service import PhoneAuthService
from ...services.supabase_auth_client import SupabaseAuthError
from ..deps import get_client_ip, get_phone_service, get_user_agent

router = APIRouter(prefix="/phone", tags=["Phone Auth"])


@router.post("/start", response_model=PhoneStartResponse)
async def start_phone_auth(
    request: PhoneStartRequest,
    service: PhoneAuthService = Depends(get_phone_service),
    ip: Optional[str] = Depends(get_client_ip),
    ua: Optional[str] = Depends(get_user_agent),
):
    """Start phone OTP authentication through Supabase."""
    try:
        return await service.start(request, ip_address=ip, user_agent=ua)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="Phone auth start failed")


@router.post("/verify", response_model=TokenResponse)
async def verify_phone_otp(
    request: PhoneVerifyRequest,
    service: PhoneAuthService = Depends(get_phone_service),
    ip: Optional[str] = Depends(get_client_ip),
    ua: Optional[str] = Depends(get_user_agent),
):
    """Verify phone OTP and authenticate user."""
    try:
        return await service.verify(request, ip_address=ip, user_agent=ua)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="OTP verification failed")


@router.post("/resend", response_model=PhoneResendResponse)
async def resend_phone_otp(
    request: PhoneResendRequest,
    service: PhoneAuthService = Depends(get_phone_service),
):
    """Resend OTP to phone number."""
    try:
        return await service.resend(request)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="OTP resend failed")
