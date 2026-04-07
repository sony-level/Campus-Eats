import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.guest_session import GuestSession
from ..repositories.guest_session_repository import GuestSessionRepository
from ..repositories.pending_auth_resumption_repository import PendingAuthResumptionRepository
from ..schemas.guest import GuestStartRequest, GuestStartResponse

logger = logging.getLogger(settings.APP_NAME)


class GuestService:
    def __init__(self, db: Session):
        self.db = db
        self.guest_repo = GuestSessionRepository(db)
        self.resumption_repo = PendingAuthResumptionRepository(db)

    def create_guest_session(self, request: GuestStartRequest) -> GuestStartResponse:
        """Create a new guest session with optional resume action."""
        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        expires = now + timedelta(hours=settings.GUEST_SESSION_TTL_HOURS)

        guest = GuestSession(
            guest_token=token,
            device_id=request.device_id,
            device_platform=request.device_platform,
            resume_action=request.resume_action,
            last_seen_at=now,
            expires_at=expires,
        )
        guest = self.guest_repo.create(guest)

        # Store resume action as pending resumption if provided
        if request.resume_action:
            self.resumption_repo.create(
                guest_session_id=guest.id,
                action_type=request.resume_action.get("type", "unknown"),
                payload=request.resume_action,
                expires_at=expires,
            )

        logger.info(f"Guest session created: {guest.id}")
        return GuestStartResponse(
            guest_token=token,
            guest_session_id=guest.id,
            expires_at=expires,
        )
