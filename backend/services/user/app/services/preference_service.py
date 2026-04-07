import logging
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.exceptions import PreferencesNotFoundError
from ..models.user_preference import UserPreference
from ..repositories.user_preference_repository import UserPreferenceRepository
from ..schemas.preferences import PreferencesUpsertRequest

logger = logging.getLogger(settings.APP_NAME)


class PreferenceService:
    def __init__(self, db: Session):
        self.repo = UserPreferenceRepository(db)

    def get_preferences(self, user_id: UUID) -> UserPreference:
        prefs = self.repo.get_by_user_id(user_id)
        if not prefs:
            raise PreferencesNotFoundError()
        return prefs

    def upsert_preferences(self, user_id: UUID, data: PreferencesUpsertRequest) -> UserPreference:
        update_data = data.model_dump(exclude_unset=True)
        prefs = self.repo.upsert(user_id, update_data)
        logger.info(f"Preferences upserted for user {user_id}")
        return prefs

    def create_defaults(self, user_id: UUID) -> UserPreference:
        existing = self.repo.get_by_user_id(user_id)
        if existing:
            return existing
        return self.repo.create_defaults(user_id)
