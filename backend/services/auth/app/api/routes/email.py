from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from ...schemas.common import StatusResponse, TokenResponse
from ...schemas.email import (
    EmailLoginRequest,
    EmailRegisterRequest,
    EmailRegisterResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from ...services.email_auth_service import EmailAuthService
from ...services.supabase_auth_client import SupabaseAuthError
from ..deps import get_client_ip, get_email_service, get_user_agent

router = APIRouter(prefix="/email", tags=["Email Auth"])


@router.post("/register", response_model=EmailRegisterResponse)
async def register_email(
    request: EmailRegisterRequest,
    service: EmailAuthService = Depends(get_email_service),
    ip: Optional[str] = Depends(get_client_ip),
    ua: Optional[str] = Depends(get_user_agent),
):
    """Register a new user via email/password through Supabase."""
    try:
        return await service.register(request, ip_address=ip, user_agent=ua)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="Registration failed")


@router.post("/login", response_model=TokenResponse)
async def login_email(
    request: EmailLoginRequest,
    service: EmailAuthService = Depends(get_email_service),
    ip: Optional[str] = Depends(get_client_ip),
    ua: Optional[str] = Depends(get_user_agent),
):
    """Login with email/password through Supabase."""
    try:
        return await service.login(request, ip_address=ip, user_agent=ua)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="Login failed")


@router.post("/forgot-password", response_model=StatusResponse)
async def forgot_password(
    request: ForgotPasswordRequest,
    service: EmailAuthService = Depends(get_email_service),
    ip: Optional[str] = Depends(get_client_ip),
):
    """Start password reset - always returns success."""
    return await service.forgot_password(request, ip_address=ip)


@router.post("/reset-password", response_model=StatusResponse)
async def reset_password(
    request: ResetPasswordRequest,
    service: EmailAuthService = Depends(get_email_service),
):
    """Finalize password reset through Supabase."""
    try:
        return await service.reset_password(request)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="Password reset failed")
