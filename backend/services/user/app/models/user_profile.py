from sqlalchemy import Boolean, Column, Index, String, Text

from ..db.base import Base
from .mixins import TimestampMixin
from .types import UUID


class UserProfile(TimestampMixin, Base):
    __tablename__ = "user_profiles"

    # Supabase Auth user id — NOT auto-generated locally
    id = Column(UUID(), primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    bio = Column(Text, nullable=True)
    campus_name = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    is_public = Column(Boolean, default=True, nullable=False)
    onboarding_completed = Column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index("ix_user_profiles_campus_name", "campus_name"),
        Index("ix_user_profiles_is_public", "is_public"),
    )
