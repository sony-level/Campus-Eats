import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..repositories.guest_session_repository import GuestSessionRepository
from ..repositories.pending_auth_resumption_repository import PendingAuthResumptionRepository

logger = logging.getLogger(settings.APP_NAME)


class ResumeActionService:
    """Handle pending guest actions that need to resume after authentication."""

    def __init__(self, db: Session):
        self.guest_repo = GuestSessionRepository(db)
        self.resumption_repo = PendingAuthResumptionRepository(db)

    def store_pending_action(
        self,
        guest_token: str,
        action_type: str,
        payload: dict[str, Any],
    ) -> None:
        """Store a pending action for a guest session."""
        guest = self.guest_repo.get_by_token(guest_token)
        if not guest:
            logger.warning(f"Guest token not found for resume action storage")
            return
        expires = datetime.now(timezone.utc) + timedelta(hours=settings.PENDING_ACTION_TTL_HOURS)
        self.resumption_repo.create(
            guest_session_id=guest.id,
            action_type=action_type,
            payload=payload,
            expires_at=expires,
        )
        logger.info(f"Pending action stored for guest {guest.id}: {action_type}")

    def consume_pending_action(self, guest_token: Optional[str]) -> Optional[dict[str, Any]]:
        """Consume and return the pending action for a guest, if any."""
        if not guest_token:
            return None
        guest = self.guest_repo.get_by_token(guest_token)
        if not guest:
            return None
        resumption = self.resumption_repo.get_pending_by_guest(guest.id)
        if not resumption:
            return None
        self.resumption_repo.mark_completed(resumption.id)
        logger.info(f"Pending action consumed for guest {guest.id}: {resumption.action_type}")
        return {"action_type": resumption.action_type, "payload": resumption.payload}
