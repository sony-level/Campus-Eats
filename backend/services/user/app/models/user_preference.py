import uuid

from sqlalchemy import Boolean, Column, String

from ..db.base import Base
from .mixins import TimestampMixin
from .types import JSONB, UUID


class UserPreference(TimestampMixin, Base):
    __tablename__ = "user_preferences"

    id = Column(UUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(), unique=True, nullable=False, index=True)
    preferred_language = Column(String(10), nullable=True)
    notifications_enabled = Column(Boolean, default=True, nullable=False)
    location_sharing_enabled = Column(Boolean, default=False, nullable=False)
    favorite_food_tags = Column(JSONB, nullable=True)
