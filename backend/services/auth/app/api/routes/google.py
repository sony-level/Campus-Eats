from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from ...schemas.common import TokenResponse
from ...schemas.google import (
    GoogleExchangeRequest,
    GoogleStartRequest,
    GoogleStartResponse,
)
from ...services.google_auth_service import GoogleAuthService
from ...services.supabase_auth_client import SupabaseAuthError
from ..deps import get_client_ip, get_google_service, get_user_agent

router = APIRouter(prefix="/google", tags=["Google Auth"])


@router.post("/start", response_model=GoogleStartResponse)
async def start_google_auth(
    request: GoogleStartRequest,
    service: GoogleAuthService = Depends(get_google_service),
    ip: Optional[str] = Depends(get_client_ip),
    ua: Optional[str] = Depends(get_user_agent),
):
    """Start Google OAuth flow through Supabase."""
    try:
        return await service.start(request, ip_address=ip, user_agent=ua)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="Google auth start failed")


@router.post("/exchange", response_model=TokenResponse)
async def exchange_google_code(
    request: GoogleExchangeRequest,
    service: GoogleAuthService = Depends(get_google_service),
    ip: Optional[str] = Depends(get_client_ip),
    ua: Optional[str] = Depends(get_user_agent),
):
    """Exchange Google auth code for authenticated session."""
    try:
        return await service.exchange(request, ip_address=ip, user_agent=ua)
    except SupabaseAuthError as e:
        raise HTTPException(status_code=e.status_code, detail="Google auth exchange failed")
