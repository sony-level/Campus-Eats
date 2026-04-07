from fastapi import APIRouter, Depends

from ...schemas.preferences import PreferencesResponse, PreferencesUpsertRequest
from ...services.preference_service import PreferenceService
from ..deps import AuthenticatedUser, get_current_user, get_preference_service

router = APIRouter(prefix="/me/preferences", tags=["Preferences"])


@router.get("", response_model=PreferencesResponse)
def get_my_preferences(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: PreferenceService = Depends(get_preference_service),
):
    """Return the current user's preferences."""
    return service.get_preferences(current_user.user_id)


@router.put("", response_model=PreferencesResponse)
def upsert_my_preferences(
    data: PreferencesUpsertRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: PreferenceService = Depends(get_preference_service),
):
    """Create or replace current user's preferences."""
    return service.upsert_preferences(current_user.user_id, data)
