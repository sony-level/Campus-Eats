import pytest

from app.schemas.guest import GuestStartRequest
from app.services.guest_service import GuestService
from app.services.resume_action_service import ResumeActionService


class TestResumeActionService:
    def test_consume_pending_action_success(self, db_session):
        # Create guest with resume action
        guest_service = GuestService(db_session)
        guest = guest_service.create_guest_session(
            GuestStartRequest(resume_action={"type": "add_to_cart", "item_id": "pizza"})
        )

        resume_service = ResumeActionService(db_session)
        action = resume_service.consume_pending_action(guest.guest_token)

        assert action is not None
        assert action["action_type"] == "add_to_cart"
        assert action["payload"]["item_id"] == "pizza"

    def test_consume_pending_action_none_when_no_guest(self, db_session):
        resume_service = ResumeActionService(db_session)
        action = resume_service.consume_pending_action(None)
        assert action is None

    def test_consume_pending_action_none_when_invalid_token(self, db_session):
        resume_service = ResumeActionService(db_session)
        action = resume_service.consume_pending_action("nonexistent-token")
        assert action is None

    def test_consume_pending_action_none_when_no_pending(self, db_session):
        # Create guest without resume action
        guest_service = GuestService(db_session)
        guest = guest_service.create_guest_session(GuestStartRequest())

        resume_service = ResumeActionService(db_session)
        action = resume_service.consume_pending_action(guest.guest_token)
        assert action is None

    def test_consume_marks_action_completed(self, db_session):
        guest_service = GuestService(db_session)
        guest = guest_service.create_guest_session(
            GuestStartRequest(resume_action={"type": "checkout", "cart_id": "abc"})
        )

        resume_service = ResumeActionService(db_session)

        # First consume should return the action
        action = resume_service.consume_pending_action(guest.guest_token)
        assert action is not None

        # Second consume should return None (already consumed)
        action2 = resume_service.consume_pending_action(guest.guest_token)
        assert action2 is None
