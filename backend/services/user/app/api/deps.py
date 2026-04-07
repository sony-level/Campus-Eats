from typing import Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..core.exceptions import UnauthorizedError
from ..db.session import get_db
from ..services.preference_service import PreferenceService
from ..services.profile_service import ProfileService
from ..services.provisioning_service import ProvisioningService


class AuthenticatedUser(BaseModel):
    """Authenticated user context passed by the gateway via X-User-Id header."""
    user_id: UUID
    user_role: str = "authenticated"


def get_current_user(
    x_user_id: Optional[str] = Header(None),
    x_user_role: Optional[str] = Header(None, alias="X-User-Role"),
) -> AuthenticatedUser:
    """Extract authenticated user context from gateway-injected headers.
    The API gateway verifies the JWT and injects X-User-Id."""
    if not x_user_id:
        raise UnauthorizedError(detail="Missing X-User-Id header. Authentication required.")
    try:
        user_id = UUID(x_user_id)
    except ValueError:
        raise UnauthorizedError(detail="Invalid user ID format")
    return AuthenticatedUser(user_id=user_id, user_role=x_user_role or "authenticated")


def get_optional_current_user(
    x_user_id: Optional[str] = Header(None),
) -> Optional[AuthenticatedUser]:
    """Optionally extract user context — for public endpoints where auth is optional."""
    if not x_user_id:
        return None
    try:
        return AuthenticatedUser(user_id=UUID(x_user_id))
    except ValueError:
        return None


def get_profile_service(db: Session = Depends(get_db)) -> ProfileService:
    return ProfileService(db)


def get_preference_service(db: Session = Depends(get_db)) -> PreferenceService:
    return PreferenceService(db)


def get_provisioning_service(db: Session = Depends(get_db)) -> ProvisioningService:
    return ProvisioningService(db)
