from fastapi import APIRouter, Depends

from ...schemas.guest import GuestStartRequest, GuestStartResponse
from ...services.guest_service import GuestService
from ..deps import get_guest_service

router = APIRouter(prefix="/guest", tags=["Guest"])


@router.post("/start", response_model=GuestStartResponse)
def start_guest_session(
    request: GuestStartRequest,
    service: GuestService = Depends(get_guest_service),
):
    """Create a new guest session."""
    return service.create_guest_session(request)
