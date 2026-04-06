import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.security import mask_identifier, normalize_email, validate_password
from ..repositories.auth_attempt_log_repository import AuthAttemptLogRepository
from ..repositories.device_session_repository import DeviceSessionRepository
from ..schemas.common import StatusResponse, TokenResponse
from ..schemas.email import (
    EmailLoginRequest,
    EmailRegisterRequest,
    EmailRegisterResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from .outbox_service import OutboxService
from .resume_action_service import ResumeActionService
from .supabase_auth_client import SupabaseAuthClient, SupabaseAuthError
from .user_provisioning_service import UserProvisioningService

logger = logging.getLogger(settings.APP_NAME)


class EmailAuthService:
    def __init__(
        self,
        db: Session,
        supabase: SupabaseAuthClient,
        user_provisioning: UserProvisioningService,
    ):
        self.db = db
        self.supabase = supabase
        self.user_provisioning = user_provisioning
        self.log_repo = AuthAttemptLogRepository(db)
        self.device_repo = DeviceSessionRepository(db)
        self.outbox = OutboxService(db)
        self.resume_service = ResumeActionService(db)

    async def register(
        self,
        request: EmailRegisterRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> EmailRegisterResponse:
        """Register a new user via email/password through Supabase."""
        email = normalize_email(request.email)
        validate_password(request.password)

        try:
            result = await self.supabase.register_email(email, request.password)
        except SupabaseAuthError as e:
            self.log_repo.create(
                identifier=mask_identifier(email),
                method="email",
                stage="register",
                status="failure",
                ip_address=ip_address,
                user_agent=user_agent,
                failure_reason=e.message,
            )
            raise

        user_data = result.get("user", result)
        supabase_user_id = UUID(user_data.get("id"))

        self.log_repo.create(
            identifier=mask_identifier(email),
            method="email",
            stage="register",
            status="success",
            ip_address=ip_address,
            user_agent=user_agent,
            supabase_user_id=supabase_user_id,
        )

        self.device_repo.upsert(
            supabase_user_id=supabase_user_id,
            device_id=request.device_id,
            platform=request.device_platform,
        )

        profile_provisioned = False
        try:
            await self.user_provisioning.ensure_profile_exists(
                supabase_user_id=supabase_user_id,
                email=email,
                provider="email",
            )
            profile_provisioned = True
        except Exception:
            logger.warning(f"User provisioning failed for {supabase_user_id}")

        self.outbox.emit("user_registered", supabase_user_id, {"method": "email"})

        if request.guest_token:
            self.outbox.emit("guest_converted", supabase_user_id, {"guest_token": request.guest_token})

        resume_action = self.resume_service.consume_pending_action(request.guest_token)

        email_confirmed = user_data.get("email_confirmed_at") is not None
        return EmailRegisterResponse(
            supabase_user_id=supabase_user_id,
            email=email,
            email_verification_required=not email_confirmed,
            profile_provisioned=profile_provisioned,
            resume_action=resume_action,
        )

    async def login(
        self,
        request: EmailLoginRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        """Login via email/password through Supabase."""
        email = normalize_email(request.email)

        try:
            result = await self.supabase.login_email(email, request.password)
        except SupabaseAuthError as e:
            self.log_repo.create(
                identifier=mask_identifier(email),
                method="email",
                stage="login",
                status="failure",
                ip_address=ip_address,
                user_agent=user_agent,
                failure_reason=e.message,
            )
            raise

        user_data = result.get("user", {})
        supabase_user_id = UUID(user_data.get("id"))

        self.log_repo.create(
            identifier=mask_identifier(email),
            method="email",
            stage="login",
            status="success",
            ip_address=ip_address,
            user_agent=user_agent,
            supabase_user_id=supabase_user_id,
        )

        self.device_repo.upsert(
            supabase_user_id=supabase_user_id,
            device_id=request.device_id,
            platform=request.device_platform,
        )

        self.outbox.emit("user_authenticated", supabase_user_id, {"method": "email"})

        resume_action = self.resume_service.consume_pending_action(request.guest_token)

        return TokenResponse(
            access_token=result.get("access_token", ""),
            refresh_token=result.get("refresh_token", ""),
            token_type="bearer",
            expires_in=result.get("expires_in", 3600),
            supabase_user_id=supabase_user_id,
            resume_action=resume_action,
        )

    async def forgot_password(
        self,
        request: ForgotPasswordRequest,
        ip_address: Optional[str] = None,
    ) -> StatusResponse:
        """Start password reset - always returns success to not leak email existence."""
        email = normalize_email(request.email)
        try:
            await self.supabase.forgot_password(email)
        except Exception:
            pass  # Never reveal if email exists

        self.log_repo.create(
            identifier=mask_identifier(email),
            method="email",
            stage="forgot_password",
            status="success",
            ip_address=ip_address,
        )
        return StatusResponse(status="ok")

    async def reset_password(
        self,
        request: ResetPasswordRequest,
    ) -> StatusResponse:
        """Finalize password reset through Supabase."""
        validate_password(request.new_password)
        token = request.reset_token or request.reset_code
        if not token:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="reset_token or reset_code is required",
            )
        await self.supabase.reset_password(token, request.new_password)
        return StatusResponse(status="password_reset_successful")
