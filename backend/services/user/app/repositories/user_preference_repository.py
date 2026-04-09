from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.user_preference import UserPreference


class UserPreferenceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_user_id(self, user_id: UUID) -> Optional[UserPreference]:
        return (
            self.db.query(UserPreference)
            .filter(UserPreference.user_id == user_id)
            .first()
        )

    def create(self, preference: UserPreference) -> UserPreference:
        self.db.add(preference)
        self.db.commit()
        self.db.refresh(preference)
        return preference

    def upsert(self, user_id: UUID, update_data: dict) -> UserPreference:
        existing = self.get_by_user_id(user_id)
        if existing:
            for key, value in update_data.items():
                setattr(existing, key, value)
            self.db.commit()
            self.db.refresh(existing)
            return existing
        else:
            pref = UserPreference(user_id=user_id, **update_data)
            self.db.add(pref)
            self.db.commit()
            self.db.refresh(pref)
            return pref

    def create_defaults(self, user_id: UUID) -> UserPreference:
        pref = UserPreference(user_id=user_id)
        self.db.add(pref)
        self.db.commit()
        self.db.refresh(pref)
        return pref
