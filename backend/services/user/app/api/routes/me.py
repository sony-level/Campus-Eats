from fastapi import APIRouter, Depends

from ...schemas.me import ProfileResponse, ProfileUpdateRequest
from ...services.profile_service import ProfileService
from ..deps import AuthenticatedUser, get_current_user, get_profile_service

router = APIRouter(prefix="/me", tags=["Me"])


@router.get("", response_model=ProfileResponse)
def get_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ProfileService = Depends(get_profile_service),
):
    """Return the authenticated user's full profile."""
    return service.get_profile(current_user.user_id)


@router.patch("", response_model=ProfileResponse)
def update_my_profile(
    data: ProfileUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ProfileService = Depends(get_profile_service),
):
    """Update the authenticated user's profile."""
    return service.update_profile(current_user.user_id, data)
