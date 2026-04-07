import logging
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..repositories.auth_outbox_event_repository import AuthOutboxEventRepository

logger = logging.getLogger(settings.APP_NAME)


class OutboxService:
    """Emit local outbox events for important auth actions."""

    def __init__(self, db: Session):
        self.repo = AuthOutboxEventRepository(db)

    def emit(self, event_type: str, aggregate_id: UUID, payload: dict[str, Any]) -> None:
        self.repo.create(
            event_type=event_type,
            aggregate_id=aggregate_id,
            payload=payload,
        )
        logger.info(f"Outbox event emitted: {event_type} for {aggregate_id}")
