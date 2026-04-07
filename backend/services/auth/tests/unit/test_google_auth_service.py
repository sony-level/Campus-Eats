from unittest.mock import AsyncMock

import pytest

from app.schemas.google import GoogleExchangeRequest, GoogleStartRequest
from app.services.google_auth_service import GoogleAuthService
from app.services.supabase_auth_client import SupabaseAuthError


@pytest.fixture
def google_service(db_session, mock_supabase, mock_user_provisioning):
    return GoogleAuthService(db_session, mock_supabase, mock_user_provisioning)


class TestGoogleStart:
    @pytest.mark.asyncio
    async def test_start_success(self, google_service, mock_supabase):
        request = GoogleStartRequest(redirect_to="https://myapp.com/callback")
        result = await google_service.start(request)

        assert result.provider == "google"
        assert "google" in result.auth_url.lower() or result.auth_url != ""
        mock_supabase.start_google_auth.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_supabase_failure(self, google_service, mock_supabase):
        mock_supabase.start_google_auth = AsyncMock(
            side_effect=SupabaseAuthError("Provider not configured", status_code=500)
        )
        request = GoogleStartRequest(redirect_to="https://myapp.com/callback")
        with pytest.raises(SupabaseAuthError):
            await google_service.start(request)


class TestGoogleExchange:
    @pytest.mark.asyncio
    async def test_exchange_success(self, google_service, mock_supabase):
        request = GoogleExchangeRequest(
            auth_code="google-auth-code",
            device_id="dev-1",
            device_platform="ios",
        )
        result = await google_service.exchange(request)

        assert result.access_token == "google-access-token"
        assert result.refresh_token == "google-refresh-token"
        assert result.supabase_user_id is not None
        mock_supabase.exchange_code_for_session.assert_called_once()

    @pytest.mark.asyncio
    async def test_exchange_failure(self, google_service, mock_supabase):
        mock_supabase.exchange_code_for_session = AsyncMock(
            side_effect=SupabaseAuthError("Invalid code", status_code=400)
        )
        request = GoogleExchangeRequest(auth_code="invalid-code")
        with pytest.raises(SupabaseAuthError):
            await google_service.exchange(request)

    @pytest.mark.asyncio
    async def test_exchange_provisions_new_user(
        self, google_service, mock_user_provisioning
    ):
        request = GoogleExchangeRequest(auth_code="google-auth-code")
        result = await google_service.exchange(request)

        assert result.is_new_user is True
        mock_user_provisioning.ensure_profile_exists.assert_called_once()

    @pytest.mark.asyncio
    async def test_exchange_creates_device_session(self, google_service, db_session):
        request = GoogleExchangeRequest(
            auth_code="google-auth-code",
            device_id="google-device",
            device_platform="android",
        )
        await google_service.exchange(request)

        from app.models.device_session import DeviceSession
        sessions = db_session.query(DeviceSession).all()
        assert len(sessions) == 1
        assert sessions[0].device_id == "google-device"
