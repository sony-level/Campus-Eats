import uuid

import pytest

from app.core.exceptions import PreferencesNotFoundError
from app.models.user_profile import UserProfile
from app.repositories.user_preference_repository import UserPreferenceRepository
from app.repositories.user_profile_repository import UserProfileRepository
from app.schemas.preferences import PreferencesUpsertRequest
from app.services.preference_service import PreferenceService


USER_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")


def _create_profile(db, user_id=USER_ID):
    repo = UserProfileRepository(db)
    return repo.create(UserProfile(id=user_id, username=f"user_{str(user_id)[:8]}"))


class TestPreferenceService:
    def test_get_preferences_not_found(self, db_session):
        svc = PreferenceService(db_session)
        with pytest.raises(PreferencesNotFoundError):
            svc.get_preferences(USER_ID)

    def test_create_defaults(self, db_session):
        svc = PreferenceService(db_session)
        prefs = svc.create_defaults(USER_ID)
        assert prefs.user_id == USER_ID
        assert prefs.notifications_enabled is True
        assert prefs.location_sharing_enabled is False

    def test_create_defaults_idempotent(self, db_session):
        svc = PreferenceService(db_session)
        first = svc.create_defaults(USER_ID)
        second = svc.create_defaults(USER_ID)
        assert first.id == second.id

    def test_upsert_creates_new(self, db_session):
        svc = PreferenceService(db_session)
        data = PreferencesUpsertRequest(preferred_language="fr", notifications_enabled=False)
        prefs = svc.upsert_preferences(USER_ID, data)
        assert prefs.preferred_language == "fr"
        assert prefs.notifications_enabled is False

    def test_upsert_updates_existing(self, db_session):
        svc = PreferenceService(db_session)
        svc.create_defaults(USER_ID)
        data = PreferencesUpsertRequest(
            preferred_language="en",
            favorite_food_tags=["pizza", "sushi"],
        )
        prefs = svc.upsert_preferences(USER_ID, data)
        assert prefs.preferred_language == "en"
        assert prefs.favorite_food_tags == ["pizza", "sushi"]

    def test_get_preferences_success(self, db_session):
        svc = PreferenceService(db_session)
        svc.create_defaults(USER_ID)
        prefs = svc.get_preferences(USER_ID)
        assert prefs.user_id == USER_ID

    def test_validate_food_tags_too_many(self):
        with pytest.raises(ValueError):
            PreferencesUpsertRequest(favorite_food_tags=["tag"] * 51)

    def test_validate_food_tags_too_long(self):
        with pytest.raises(ValueError):
            PreferencesUpsertRequest(favorite_food_tags=["x" * 51])
