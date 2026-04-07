from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Index, String

from ..db.base import Base
from .mixins import TimestampMixin, UUIDPrimaryKeyMixin
from .types import JSONB, UUID


class PendingAuthResumption(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pending_auth_resumptions"

    guest_session_id = Column(
        UUID(),
        ForeignKey("guest_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    supabase_user_id = Column(UUID(), nullable=True)
    action_type = Column(String(100), nullable=False)
    payload = Column(JSONB, nullable=False, default=dict)
    status = Column(String(20), nullable=False, default="pending")
    expires_at = Column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index("ix_pending_resumptions_guest", "guest_session_id", "status"),
        Index("ix_pending_resumptions_user", "supabase_user_id", "status"),
    )
