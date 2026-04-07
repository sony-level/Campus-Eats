import uuid

import pytest

from app.core.exceptions import ProfileNotFoundError, UsernameAlreadyTakenError
from app.models.user_profile import UserProfile
from app.repositories.user_profile_repository import UserProfileRepository
from app.schemas.me import ProfileUpdateRequest
from app.services.profile_service import ProfileService


USER_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
OTHER_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


def _create_profile(db, user_id=USER_ID, username="testuser"):
    repo = UserProfileRepository(db)
    profile = UserProfile(id=user_id, username=username, display_name="Test")
    return repo.create(profile)


class TestProfileService:
    def test_get_profile_success(self, db_session):
        _create_profile(db_session)
        svc = ProfileService(db_session)
        profile = svc.get_profile(USER_ID)
        assert profile.username == "testuser"

    def test_get_profile_not_found(self, db_session):
        svc = ProfileService(db_session)
        with pytest.raises(ProfileNotFoundError):
            svc.get_profile(USER_ID)

    def test_update_profile_success(self, db_session):
        _create_profile(db_session)
        svc = ProfileService(db_session)
        updated = svc.update_profile(USER_ID, ProfileUpdateRequest(display_name="New Name"))
        assert updated.display_name == "New Name"

    def test_update_username_success(self, db_session):
        _create_profile(db_session)
        svc = ProfileService(db_session)
        updated = svc.update_profile(USER_ID, ProfileUpdateRequest(username="new_name"))
        assert updated.username == "new_name"

    def test_update_username_duplicate(self, db_session):
        _create_profile(db_session, user_id=USER_ID, username="user_one")
        _create_profile(db_session, user_id=OTHER_ID, username="user_two")
        svc = ProfileService(db_session)
        with pytest.raises(UsernameAlreadyTakenError):
            svc.update_profile(USER_ID, ProfileUpdateRequest(username="user_two"))

    def test_update_profile_not_found(self, db_session):
        svc = ProfileService(db_session)
        with pytest.raises(ProfileNotFoundError):
            svc.update_profile(USER_ID, ProfileUpdateRequest(display_name="X"))

    def test_normalize_username(self, db_session):
        _create_profile(db_session)
        svc = ProfileService(db_session)
        updated = svc.update_profile(USER_ID, ProfileUpdateRequest(username="  NEW_USER  "))
        assert updated.username == "new_user"

    def test_public_profile_visible(self, db_session):
        _create_profile(db_session)
        svc = ProfileService(db_session)
        result = svc.get_public_profile(USER_ID)
        assert result is not None

    def test_private_profile_hidden(self, db_session):
        repo = UserProfileRepository(db_session)
        profile = UserProfile(id=USER_ID, username="private_user", is_public=False)
        repo.create(profile)
        svc = ProfileService(db_session)
        result = svc.get_public_profile(USER_ID, requester_id=OTHER_ID)
        assert result is None

    def test_private_profile_visible_to_self(self, db_session):
        repo = UserProfileRepository(db_session)
        profile = UserProfile(id=USER_ID, username="private_user", is_public=False)
        repo.create(profile)
        svc = ProfileService(db_session)
        result = svc.get_public_profile(USER_ID, requester_id=USER_ID)
        assert result is not None
