from fastapi import APIRouter, Depends

from ...schemas.common import StatusResponse
from ...schemas.session import (
    LogoutAllResponse,
    LogoutRequest,
    MeResponse,
    RefreshRequest,
    RefreshResponse,
)
from ...services.session_service import SessionService
from ..deps import get_access_token, get_session_service

router = APIRouter(tags=["Session"])


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_session(
    request: RefreshRequest,
    service: SessionService = Depends(get_session_service),
):
    """Refresh session tokens."""
    return await service.refresh(request)


@router.post("/logout", response_model=StatusResponse)
async def logout(
    request: LogoutRequest,
    service: SessionService = Depends(get_session_service),
    token: str = Depends(get_access_token),
):
    """Revoke current session."""
    return await service.logout(request, access_token=token)


@router.post("/logout-all", response_model=LogoutAllResponse)
async def logout_all(
    service: SessionService = Depends(get_session_service),
    token: str = Depends(get_access_token),
):
    """Revoke all sessions for current user."""
    return await service.logout_all(access_token=token)


@router.get("/me", response_model=MeResponse)
async def get_me(
    service: SessionService = Depends(get_session_service),
    token: str = Depends(get_access_token),
):
    """Return current authenticated user context."""
    return await service.get_me(access_token=token)
