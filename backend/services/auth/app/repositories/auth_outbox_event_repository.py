from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.auth_outbox_event import AuthOutboxEvent


class AuthOutboxEventRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        event_type: str,
        aggregate_id: UUID,
        payload: dict[str, Any],
    ) -> AuthOutboxEvent:
        event = AuthOutboxEvent(
            event_type=event_type,
            aggregate_id=aggregate_id,
            payload=payload,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event
