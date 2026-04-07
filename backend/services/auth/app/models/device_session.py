from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Index, String

from ..db.base import Base
from .mixins import TimestampMixin, UUIDPrimaryKeyMixin
from .types import UUID


class DeviceSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "device_sessions"

    supabase_user_id = Column(UUID(), nullable=False, index=True)
    device_id = Column(String(255), nullable=True)
    platform = Column(String(50), nullable=True)
    push_token = Column(String(512), nullable=True)
    last_seen_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_device_sessions_user_device", "supabase_user_id", "device_id"),
    )
