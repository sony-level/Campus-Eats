from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from ...core.exceptions import ProfileNotFoundError
from ...schemas.public import PublicProfileResponse
from ...services.profile_service import ProfileService
from ..deps import AuthenticatedUser, get_optional_current_user, get_profile_service

router = APIRouter(tags=["Public Profiles"])


@router.get("/by-username/{username}", response_model=PublicProfileResponse)
def get_profile_by_username(
    username: str,
    current_user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    service: ProfileService = Depends(get_profile_service),
):
    """Return public profile by username. Private profiles are hidden from others."""
    requester_id = current_user.user_id if current_user else None
    profile = service.get_public_profile_by_username(username, requester_id=requester_id)
    if not profile:
        raise ProfileNotFoundError(detail="Profile not found or is private")
    return profile


@router.get("/{user_id}", response_model=PublicProfileResponse)
def get_profile_by_id(
    user_id: UUID,
    current_user: Optional[AuthenticatedUser] = Depends(get_optional_current_user),
    service: ProfileService = Depends(get_profile_service),
):
    """Return public profile by user ID. Private profiles are hidden from others."""
    requester_id = current_user.user_id if current_user else None
    profile = service.get_public_profile(user_id, requester_id=requester_id)
    if not profile:
        raise ProfileNotFoundError(detail="Profile not found or is private")
    return profile
