import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.exceptions import ProfileNotFoundError, UsernameAlreadyTakenError
from ..models.user_profile import UserProfile
from ..repositories.user_profile_repository import UserProfileRepository
from ..schemas.common import normalize_username
from ..schemas.me import ProfileUpdateRequest

logger = logging.getLogger(settings.APP_NAME)


class ProfileService:
    def __init__(self, db: Session):
        self.repo = UserProfileRepository(db)

    def get_profile(self, user_id: UUID) -> UserProfile:
        profile = self.repo.get_by_id(user_id)
        if not profile:
            raise ProfileNotFoundError()
        return profile

    def get_profile_or_none(self, user_id: UUID) -> Optional[UserProfile]:
        return self.repo.get_by_id(user_id)

    def get_by_username(self, username: str) -> Optional[UserProfile]:
        return self.repo.get_by_username(normalize_username(username))

    def update_profile(self, user_id: UUID, data: ProfileUpdateRequest) -> UserProfile:
        profile = self.repo.get_by_id(user_id)
        if not profile:
            raise ProfileNotFoundError()

        update_data = data.model_dump(exclude_unset=True)

        # Validate username uniqueness if changing
        if "username" in update_data and update_data["username"] is not None:
            update_data["username"] = normalize_username(update_data["username"])
            if self.repo.username_exists(update_data["username"], exclude_user_id=user_id):
                raise UsernameAlreadyTakenError(update_data["username"])

        profile = self.repo.update(profile, update_data)
        logger.info(f"Profile updated for user {user_id}")
        return profile

    def get_public_profile(self, user_id: UUID, requester_id: Optional[UUID] = None) -> Optional[UserProfile]:
        """Return profile if public, or if requester is the same user.
        Design choice: private profiles return None (404) to other users."""
        profile = self.repo.get_by_id(user_id)
        if not profile:
            return None
        if profile.is_public or (requester_id and requester_id == user_id):
            return profile
        return None

    def get_public_profile_by_username(self, username: str, requester_id: Optional[UUID] = None) -> Optional[UserProfile]:
        profile = self.repo.get_by_username(normalize_username(username))
        if not profile:
            return None
        if profile.is_public or (requester_id and requester_id == profile.id):
            return profile
        return None
