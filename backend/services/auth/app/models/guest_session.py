from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Index, String

from ..db.base import Base
from .mixins import TimestampMixin, UUIDPrimaryKeyMixin
from .types import JSONB, UUID


class GuestSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "guest_sessions"

    guest_token = Column(String(255), unique=True, nullable=False, index=True)
    device_id = Column(String(255), nullable=True)
    device_platform = Column(String(50), nullable=True)
    resume_action = Column(JSONB, nullable=True)
    last_seen_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    expires_at = Column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index("ix_guest_sessions_expires_at", "expires_at"),
    )
