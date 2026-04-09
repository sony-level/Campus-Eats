import uuid

import pytest

from app.repositories.user_preference_repository import UserPreferenceRepository
from app.schemas.internal import ProvisionRequest
from app.services.provisioning_service import ProvisioningService


USER_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")


class TestProvisioningService:
    def test_provision_success(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="email",
            email="alice@example.com",
            display_name_hint="Alice",
        )
        result = svc.provision(req)
        assert result.created is True
        assert result.profile.id == USER_ID
        assert result.profile.display_name == "Alice"

    def test_provision_idempotent(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="email",
            email="alice@example.com",
        )
        first = svc.provision(req)
        second = svc.provision(req)
        assert first.created is True
        assert second.created is False
        assert first.profile.id == second.profile.id

    def test_provision_creates_default_preferences(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="phone",
            phone_number="+33600000000",
        )
        svc.provision(req)
        pref_repo = UserPreferenceRepository(db_session)
        prefs = pref_repo.get_by_user_id(USER_ID)
        assert prefs is not None
        assert prefs.notifications_enabled is True

    def test_derive_username_from_display_name(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="email",
            display_name_hint="John Doe",
        )
        result = svc.provision(req)
        assert result.profile.username == "john_doe"

    def test_derive_username_from_email(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="email",
            email="bob.smith@example.com",
        )
        result = svc.provision(req)
        assert result.profile.username == "bob_smith"

    def test_derive_username_from_phone(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="phone",
            phone_number="+33612345678",
        )
        result = svc.provision(req)
        assert result.profile.username == "user_5678"

    def test_derive_username_fallback_random(self, db_session):
        svc = ProvisioningService(db_session)
        req = ProvisionRequest(
            auth_user_id=USER_ID,
            login_method="google",
        )
        result = svc.provision(req)
        assert result.profile.username.startswith("user_")
        assert len(result.profile.username) > 5
