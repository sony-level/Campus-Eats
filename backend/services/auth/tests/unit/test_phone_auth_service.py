import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.schemas.phone import PhoneStartRequest, PhoneVerifyRequest, PhoneResendRequest
from app.services.phone_auth_service import PhoneAuthService
from app.services.supabase_auth_client import SupabaseAuthClient, SupabaseAuthError
from app.services.user_provisioning_service import UserProvisioningService


@pytest.fixture
def phone_service(db_session, mock_supabase, mock_user_provisioning):
    return PhoneAuthService(db_session, mock_supabase, mock_user_provisioning)


class TestPhoneAuthStart:
    @pytest.mark.asyncio
    async def test_start_success(self, phone_service, mock_supabase):
        request = PhoneStartRequest(phone_number="+33612345678")
        result = await phone_service.start(request, ip_address="127.0.0.1")

        assert result.status == "otp_sent"
        assert result.channel == "sms"
        assert "***" in result.masked_destination
        mock_supabase.start_phone_auth.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_failure_supabase_error(self, phone_service, mock_supabase):
        mock_supabase.start_phone_auth = AsyncMock(
            side_effect=SupabaseAuthError("Rate limited", status_code=429)
        )
        request = PhoneStartRequest(phone_number="+33612345678")

        with pytest.raises(SupabaseAuthError):
            await phone_service.start(request)

    @pytest.mark.asyncio
    async def test_start_logs_attempt(self, phone_service, db_session):
        request = PhoneStartRequest(phone_number="+33612345678")
        await phone_service.start(request, ip_address="10.0.0.1", user_agent="TestAgent")

        from app.models.auth_attempt_log import AuthAttemptLog
        logs = db_session.query(AuthAttemptLog).all()
        assert len(logs) == 1
        assert logs[0].method == "phone"
        assert logs[0].stage == "start"
        assert logs[0].status == "success"
        assert logs[0].ip_address == "10.0.0.1"


class TestPhoneAuthVerify:
    @pytest.mark.asyncio
    async def test_verify_success(self, phone_service, mock_supabase):
        request = PhoneVerifyRequest(
            phone_number="+33612345678",
            otp_code="123456",
            device_id="dev-1",
            device_platform="ios",
        )
        result = await phone_service.verify(request)

        assert result.access_token == "test-access-token"
        assert result.refresh_token == "test-refresh-token"
        assert result.supabase_user_id is not None
        mock_supabase.verify_phone_otp.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_invalid_otp(self, phone_service, mock_supabase):
        mock_supabase.verify_phone_otp = AsyncMock(
            side_effect=SupabaseAuthError("Invalid OTP", status_code=400)
        )
        request = PhoneVerifyRequest(phone_number="+33612345678", otp_code="000000")

        with pytest.raises(SupabaseAuthError):
            await phone_service.verify(request)

    @pytest.mark.asyncio
    async def test_verify_creates_device_session(self, phone_service, db_session):
        request = PhoneVerifyRequest(
            phone_number="+33612345678",
            otp_code="123456",
            device_id="my-device",
            device_platform="android",
        )
        await phone_service.verify(request)

        from app.models.device_session import DeviceSession
        sessions = db_session.query(DeviceSession).all()
        assert len(sessions) == 1
        assert sessions[0].device_id == "my-device"
        assert sessions[0].platform == "android"

    @pytest.mark.asyncio
    async def test_verify_calls_user_provisioning_for_new_user(
        self, phone_service, mock_user_provisioning
    ):
        request = PhoneVerifyRequest(phone_number="+33612345678", otp_code="123456")
        result = await phone_service.verify(request)

        assert result.is_new_user is True
        mock_user_provisioning.ensure_profile_exists.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_consumes_resume_action(self, phone_service, db_session):
        # Create a guest session with resume action first
        from app.services.guest_service import GuestService
        from app.schemas.guest import GuestStartRequest

        guest_service = GuestService(db_session)
        guest = guest_service.create_guest_session(
            GuestStartRequest(resume_action={"type": "add_to_cart", "item_id": "pizza"})
        )

        request = PhoneVerifyRequest(
            phone_number="+33612345678",
            otp_code="123456",
            guest_token=guest.guest_token,
        )
        result = await phone_service.verify(request)

        assert result.resume_action is not None
        assert result.resume_action["action_type"] == "add_to_cart"


class TestPhoneResend:
    @pytest.mark.asyncio
    async def test_resend_success(self, phone_service, mock_supabase):
        request = PhoneResendRequest(phone_number="+33612345678")
        result = await phone_service.resend(request)

        assert result.status == "otp_resent"
        assert result.retry_after_seconds == 60
        mock_supabase.resend_phone_otp.assert_called_once()
