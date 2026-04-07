from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.user_profile import UserProfile


class UserProfileRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: UUID) -> Optional[UserProfile]:
        return self.db.query(UserProfile).filter(UserProfile.id == user_id).first()

    def get_by_username(self, username: str) -> Optional[UserProfile]:
        return (
            self.db.query(UserProfile)
            .filter(UserProfile.username == username)
            .first()
        )

    def username_exists(self, username: str, exclude_user_id: Optional[UUID] = None) -> bool:
        query = self.db.query(UserProfile).filter(UserProfile.username == username)
        if exclude_user_id:
            query = query.filter(UserProfile.id != exclude_user_id)
        return query.first() is not None

    def create(self, profile: UserProfile) -> UserProfile:
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def update(self, profile: UserProfile, update_data: dict) -> UserProfile:
        for key, value in update_data.items():
            if value is not None:
                setattr(profile, key, value)
        self.db.commit()
        self.db.refresh(profile)
        return profile
