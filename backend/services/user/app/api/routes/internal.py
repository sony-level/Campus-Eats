from uuid import UUID

from fastapi import APIRouter, Depends

from ...core.exceptions import ProfileNotFoundError
from ...schemas.internal import InternalProfileResponse, ProvisionRequest, ProvisionResponse
from ...services.profile_service import ProfileService
from ...services.provisioning_service import ProvisioningService
from ..deps import get_profile_service, get_provisioning_service

router = APIRouter(prefix="/internal/users", tags=["Internal"])


@router.post("/provision", response_model=ProvisionResponse)
def provision_profile(
    request: ProvisionRequest,
    service: ProvisioningService = Depends(get_provisioning_service),
):
    """Create a profile after successful authentication. Idempotent."""
    return service.provision(request)


@router.get("/{user_id}", response_model=InternalProfileResponse)
def get_internal_profile(
    user_id: UUID,
    service: ProfileService = Depends(get_profile_service),
):
    """Return internal profile data for gateway or internal services."""
    profile = service.get_profile_or_none(user_id)
    if not profile:
        raise ProfileNotFoundError()
    return profile
