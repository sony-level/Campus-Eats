from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Index, String

from ..db.base import Base
from .mixins import UUIDPrimaryKeyMixin
from .types import JSONB, UUID


class AuthOutboxEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "auth_outbox_events"

    event_type = Column(String(100), nullable=False, index=True)
    aggregate_id = Column(UUID(), nullable=False)
    payload = Column(JSONB, nullable=False, default=dict)
    published_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_auth_outbox_unpublished", "event_type", "published_at"),
    )
