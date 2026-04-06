from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Index, String, Text

from ..db.base import Base
from .mixins import UUIDPrimaryKeyMixin
from .types import UUID


class AuthAttemptLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "auth_attempt_logs"

    identifier = Column(String(255), nullable=False, index=True)
    method = Column(String(50), nullable=False)
    stage = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    failure_reason = Column(Text, nullable=True)
    supabase_user_id = Column(UUID(), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_auth_attempt_logs_method_status", "method", "status"),
    )
