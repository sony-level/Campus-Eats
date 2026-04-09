import logging
import random
import string
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.exceptions import ProfileProvisioningError
from ..models.user_profile import UserProfile
from ..repositories.user_preference_repository import UserPreferenceRepository
from ..repositories.user_profile_repository import UserProfileRepository
from ..schemas.common import normalize_username
from ..schemas.internal import ProvisionRequest, ProvisionResponse
from ..schemas.me import ProfileResponse

logger = logging.getLogger(settings.APP_NAME)


class ProvisioningService:
    def __init__(self, db: Session):
        self.db = db
        self.profile_repo = UserProfileRepository(db)
        self.pref_repo = UserPreferenceRepository(db)

    def provision(self, request: ProvisionRequest) -> ProvisionResponse:
        """Create a profile after authentication. Idempotent: returns existing profile if found."""
        existing = self.profile_repo.get_by_id(request.auth_user_id)
        if existing:
            logger.info(f"Profile already exists for user {request.auth_user_id}")
            return ProvisionResponse(
                profile=ProfileResponse.model_validate(existing),
                created=False,
            )

        try:
            username = self._derive_username(request)
            profile = UserProfile(
                id=request.auth_user_id,
                username=username,
                display_name=request.display_name_hint,
                avatar_url=request.avatar_url_hint,
            )
            profile = self.profile_repo.create(profile)
            self.pref_repo.create_defaults(request.auth_user_id)
            logger.info(f"Profile provisioned for user {request.auth_user_id} with username={username}")
            return ProvisionResponse(
                profile=ProfileResponse.model_validate(profile),
                created=True,
            )
        except Exception as e:
            logger.error(f"Provisioning failed for {request.auth_user_id}: {e}")
            raise ProfileProvisioningError(detail=str(e))

    def _derive_username(self, request: ProvisionRequest) -> str:
        """Derive a unique username from available hints or generate one."""
        # Try from display_name_hint
        if request.display_name_hint:
            candidate = normalize_username(
                request.display_name_hint.replace(" ", "_")
            )
            if len(candidate) >= 3 and not self.profile_repo.username_exists(candidate):
                return candidate

        # Try from email prefix
        if request.email and "@" in request.email:
            prefix = request.email.split("@")[0]
            candidate = normalize_username(prefix.replace(".", "_").replace("-", "_"))
            if len(candidate) >= 3 and not self.profile_repo.username_exists(candidate):
                return candidate

        # Try from phone
        if request.phone_number:
            candidate = f"user_{request.phone_number[-4:]}"
            if not self.profile_repo.username_exists(candidate):
                return candidate

        # Generate random username
        for _ in range(10):
            suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
            candidate = f"user_{suffix}"
            if not self.profile_repo.username_exists(candidate):
                return candidate

        raise ProfileProvisioningError(detail="Could not generate a unique username")
