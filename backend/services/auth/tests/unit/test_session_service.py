import uuid
from unittest.mock import AsyncMock

import pytest

from app.schemas.session import LogoutRequest, RefreshRequest
from app.services.session_service import SessionService
from app.services.supabase_auth_client import SupabaseAuthError


@pytest.fixture
def session_service(db_session, mock_supabase):
    return SessionService(db_session, mock_supabase)


class TestRefresh:
    @pytest.mark.asyncio
    async def test_refresh_success(self, session_service, mock_supabase):
        request = RefreshRequest(refresh_token="valid-refresh-token")
        result = await session_service.refresh(request)

        assert result.access_token == "new-access-token"
        assert result.refresh_token == "new-refresh-token"
        assert result.expires_in == 3600
        mock_supabase.refresh_session.assert_called_once()

    @pytest.mark.asyncio
    async def test_refresh_failure(self, session_service, mock_supabase):
        mock_supabase.refresh_session = AsyncMock(
            side_effect=SupabaseAuthError("Invalid refresh token", status_code=401)
        )
        request = RefreshRequest(refresh_token="expired-token")

        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            await session_service.refresh(request)
        assert exc_info.value.status_code == 401


class TestLogout:
    @pytest.mark.asyncio
    async def test_logout_success(self, session_service):
        request = LogoutRequest()
        result = await session_service.logout(request, access_token="valid-token")
        assert result.status == "logged_out"

    @pytest.mark.asyncio
    async def test_logout_with_device_id(self, session_service, mock_supabase):
        request = LogoutRequest(device_id="dev-1")
        result = await session_service.logout(request, access_token="valid-token")
        assert result.status == "logged_out"


class TestLogoutAll:
    @pytest.mark.asyncio
    async def test_logout_all_success(self, session_service, mock_supabase):
        result = await session_service.logout_all(access_token="valid-token")
        assert result.status == "all_sessions_revoked"
        assert result.revoked_sessions_count >= 0
        mock_supabase.logout_all.assert_called_once()

    @pytest.mark.asyncio
    async def test_logout_all_unauthenticated(self, session_service, mock_supabase):
        mock_supabase.get_user = AsyncMock(
            side_effect=SupabaseAuthError("Unauthorized", status_code=401)
        )
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            await session_service.logout_all(access_token="invalid-token")
        assert exc_info.value.status_code == 401


class TestGetMe:
    @pytest.mark.asyncio
    async def test_get_me_success(self, session_service, mock_supabase):
        result = await session_service.get_me(access_token="valid-token")

        assert result.supabase_user_id is not None
        assert result.is_guest is False
        assert result.primary_method == "phone"
        mock_supabase.get_user.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_me_unauthenticated(self, session_service, mock_supabase):
        mock_supabase.get_user = AsyncMock(
            side_effect=SupabaseAuthError("Unauthorized", status_code=401)
        )
        from fastapi import HTTPException
        with pytest.raises(HTTPException):
            await session_service.get_me(access_token="bad-token")
