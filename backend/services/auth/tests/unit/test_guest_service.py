import pytest
from app.services.guest_service import GuestService
from app.schemas.guest import GuestStartRequest


class TestGuestService:
    def test_create_guest_session_success(self, db_session):
        service = GuestService(db_session)
        request = GuestStartRequest(device_id="device-1", device_platform="android")
        result = service.create_guest_session(request)

        assert result.guest_token is not None
        assert len(result.guest_token) > 10
        assert result.guest_session_id is not None
        assert result.expires_at is not None

    def test_create_guest_session_minimal(self, db_session):
        service = GuestService(db_session)
        request = GuestStartRequest()
        result = service.create_guest_session(request)

        assert result.guest_token is not None
        assert result.guest_session_id is not None

    def test_create_guest_session_with_resume_action(self, db_session):
        service = GuestService(db_session)
        resume = {"type": "add_to_cart", "item_id": "pizza-123"}
        request = GuestStartRequest(
            device_id="device-1",
            resume_action=resume,
        )
        result = service.create_guest_session(request)

        assert result.guest_token is not None
        # Verify the pending resumption was stored
        from app.repositories.pending_auth_resumption_repository import PendingAuthResumptionRepository
        from app.repositories.guest_session_repository import GuestSessionRepository

        guest_repo = GuestSessionRepository(db_session)
        guest = guest_repo.get_by_token(result.guest_token)
        assert guest is not None
        assert guest.resume_action == resume

        resumption_repo = PendingAuthResumptionRepository(db_session)
        pending = resumption_repo.get_pending_by_guest(guest.id)
        assert pending is not None
        assert pending.action_type == "add_to_cart"

    def test_create_guest_session_unique_tokens(self, db_session):
        service = GuestService(db_session)
        request = GuestStartRequest()
        result1 = service.create_guest_session(request)
        result2 = service.create_guest_session(request)

        assert result1.guest_token != result2.guest_token
        assert result1.guest_session_id != result2.guest_session_id
