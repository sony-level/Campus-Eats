import logging
from typing import Optional
from uuid import UUID

import httpx

from ..core.config import settings

logger = logging.getLogger(settings.APP_NAME)


class UserProvisioningError(Exception):
    """Raised when user-service provisioning fails."""
    pass


class UserProvisioningService:
    """Lightweight HTTP client to call the user service for profile provisioning."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.USER_SERVICE_BASE_URL).rstrip("/")

    async def ensure_profile_exists(
        self,
        supabase_user_id: UUID,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> dict:
        """Call user service to provision a profile if it does not exist yet."""
        payload = {
            "supabase_user_id": str(supabase_user_id),
            "email": email,
            "phone": phone,
            "provider": provider,
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.base_url}/v1/users/provision",
                    json=payload,
                )
            if resp.status_code in (200, 201):
                return resp.json()
            logger.warning(
                f"User provisioning returned {resp.status_code} for user {supabase_user_id}"
            )
            return {"provisioned": False}
        except httpx.RequestError as exc:
            logger.error(f"User provisioning request failed: {exc}")
            raise UserProvisioningError("Failed to contact user service") from exc
