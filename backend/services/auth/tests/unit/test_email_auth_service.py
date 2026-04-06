import uuid
from unittest.mock import AsyncMock

import pytest

from app.schemas.email import (
    EmailLoginRequest,
    EmailRegisterRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.services.email_auth_service import EmailAuthService
from app.services.supabase_auth_client import SupabaseAuthError


@pytest.fixture
def email_service(db_session, mock_supabase, mock_user_provisioning):
    return EmailAuthService(db_session, mock_supabase, mock_user_provisioning)


class TestEmailRegister:
    @pytest.mark.asyncio
    async def test_register_success(self, email_service, mock_supabase):
        request = EmailRegisterRequest(
            email="newuser@example.com", password="securepass123"
        )
        result = await email_service.register(request)

        assert result.email == "newuser@example.com"
        assert result.supabase_user_id is not None
        assert result.email_verification_required is True
        mock_supabase.register_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_register_provisions_user(self, email_service, mock_user_provisioning):
        request = EmailRegisterRequest(
            email="newuser@example.com", password="securepass123"
        )
        result = await email_service.register(request)

        assert result.profile_provisioned is True
        mock_user_provisioning.ensure_profile_exists.assert_called_once()

    @pytest.mark.asyncio
    async def test_register_supabase_failure(self, email_service, mock_supabase):
        mock_supabase.register_email = AsyncMock(
            side_effect=SupabaseAuthError("Email already registered", status_code=422)
        )
        request = EmailRegisterRequest(
            email="existing@example.com", password="securepass123"
        )
        with pytest.raises(SupabaseAuthError):
            await email_service.register(request)

    @pytest.mark.asyncio
    async def test_register_logs_attempt(self, email_service, db_session):
        request = EmailRegisterRequest(
            email="newuser@example.com", password="securepass123"
        )
        await email_service.register(request, ip_address="10.0.0.1")

        from app.models.auth_attempt_log import AuthAttemptLog
        logs = db_session.query(AuthAttemptLog).all()
        assert len(logs) == 1
        assert logs[0].method == "email"
        assert logs[0].stage == "register"
        assert logs[0].status == "success"


class TestEmailLogin:
    @pytest.mark.asyncio
    async def test_login_success(self, email_service, mock_supabase):
        request = EmailLoginRequest(
            email="user@example.com", password="securepass123"
        )
        result = await email_service.login(request)

        assert result.access_token == "email-access-token"
        assert result.refresh_token == "email-refresh-token"
        assert result.supabase_user_id is not None
        mock_supabase.login_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_login_supabase_failure(self, email_service, mock_supabase):
        mock_supabase.login_email = AsyncMock(
            side_effect=SupabaseAuthError("Invalid credentials", status_code=400)
        )
        request = EmailLoginRequest(
            email="user@example.com", password="wrongpassword"
        )
        with pytest.raises(SupabaseAuthError):
            await email_service.login(request)


class TestForgotPassword:
    @pytest.mark.asyncio
    async def test_forgot_password_always_returns_ok(self, email_service):
        """Must not reveal whether email exists."""
        request = ForgotPasswordRequest(email="unknown@example.com")
        result = await email_service.forgot_password(request)
        assert result.status == "ok"

    @pytest.mark.asyncio
    async def test_forgot_password_even_on_failure(self, email_service, mock_supabase):
        """Even if Supabase fails, return success to not leak info."""
        mock_supabase.forgot_password = AsyncMock(side_effect=Exception("Network error"))
        request = ForgotPasswordRequest(email="user@example.com")
        result = await email_service.forgot_password(request)
        assert result.status == "ok"


class TestResetPassword:
    @pytest.mark.asyncio
    async def test_reset_password_success(self, email_service, mock_supabase):
        request = ResetPasswordRequest(
            reset_token="valid-token", new_password="newpassword123"
        )
        result = await email_service.reset_password(request)
        assert result.status == "password_reset_successful"
        mock_supabase.reset_password.assert_called_once()

    @pytest.mark.asyncio
    async def test_reset_password_supabase_failure(self, email_service, mock_supabase):
        mock_supabase.reset_password = AsyncMock(
            side_effect=SupabaseAuthError("Invalid token", status_code=400)
        )
        request = ResetPasswordRequest(
            reset_token="expired-token", new_password="newpassword123"
        )
        with pytest.raises(SupabaseAuthError):
            await email_service.reset_password(request)
