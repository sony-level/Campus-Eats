import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime

from .types import UUID


class TimestampMixin:
    """Reusable mixin for created_at / updated_at columns."""
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class UUIDPrimaryKeyMixin:
    """Reusable mixin for UUID primary key."""
    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
