import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.security import mask_identifier, normalize_phone
from ..repositories.auth_attempt_log_repository import AuthAttemptLogRepository
from ..repositories.device_session_repository import DeviceSessionRepository
from ..schemas.common import TokenResponse
from ..schemas.phone import (
    PhoneResendRequest,
    PhoneResendResponse,
    PhoneStartRequest,
    PhoneStartResponse,
    PhoneVerifyRequest,
)
from .outbox_service import OutboxService
from .resume_action_service import ResumeActionService
from .supabase_auth_client import SupabaseAuthClient, SupabaseAuthError
from .user_provisioning_service import UserProvisioningService

logger = logging.getLogger(settings.APP_NAME)


class PhoneAuthService:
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

    async def start(
        self,
        request: PhoneStartRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> PhoneStartResponse:
        """Start phone OTP authentication through Supabase."""
        phone = normalize_phone(request.phone_number)

        try:
            await self.supabase.start_phone_auth(phone)
            self.log_repo.create(
                identifier=mask_identifier(phone),
                method="phone",
                stage="start",
                status="success",
                ip_address=ip_address,
                user_agent=user_agent,
            )
        except SupabaseAuthError as e:
            self.log_repo.create(
                identifier=mask_identifier(phone),
                method="phone",
                stage="start",
                status="failure",
                ip_address=ip_address,
                user_agent=user_agent,
                failure_reason=e.message,
            )
            raise

        masked = f"{phone[:4]}***{phone[-2:]}"
        return PhoneStartResponse(
            status="otp_sent",
            channel="sms",
            masked_destination=masked,
            retry_after_seconds=60,
        )

    async def verify(
        self,
        request: PhoneVerifyRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        """Verify phone OTP and create an authenticated session."""
        phone = normalize_phone(request.phone_number)

        try:
            result = await self.supabase.verify_phone_otp(phone, request.otp_code)
        except SupabaseAuthError as e:
            self.log_repo.create(
                identifier=mask_identifier(phone),
                method="phone",
                stage="verify",
                status="failure",
                ip_address=ip_address,
                user_agent=user_agent,
                failure_reason=e.message,
            )
            raise

        user_data = result.get("user", {})
        supabase_user_id = UUID(user_data.get("id"))
        is_new = user_data.get("created_at") == user_data.get("last_sign_in_at")

        self.log_repo.create(
            identifier=mask_identifier(phone),
            method="phone",
            stage="verify",
            status="success",
            ip_address=ip_address,
            user_agent=user_agent,
            supabase_user_id=supabase_user_id,
        )

        # Track device session
        self.device_repo.upsert(
            supabase_user_id=supabase_user_id,
            device_id=request.device_id,
            platform=request.device_platform,
        )

        # Provision user profile if new
        profile_provisioned = False
        if is_new:
            try:
                await self.user_provisioning.ensure_profile_exists(
                    supabase_user_id=supabase_user_id,
                    phone=phone,
                    provider="phone",
                )
                profile_provisioned = True
            except Exception:
                logger.warning(f"User provisioning failed for {supabase_user_id}")

        # Outbox event
        event_type = "user_registered" if is_new else "user_authenticated"
        self.outbox.emit(event_type, supabase_user_id, {"method": "phone"})

        # Guest conversion
        if is_new and request.guest_token:
            self.outbox.emit("guest_converted", supabase_user_id, {"guest_token": request.guest_token})

        # Resume action
        resume_action = self.resume_service.consume_pending_action(request.guest_token)

        session = result.get("session", result)
        return TokenResponse(
            access_token=session.get("access_token", ""),
            refresh_token=session.get("refresh_token", ""),
            token_type="bearer",
            expires_in=session.get("expires_in", 3600),
            supabase_user_id=supabase_user_id,
            is_new_user=is_new,
            profile_provisioned=profile_provisioned,
            resume_action=resume_action,
        )

    async def resend(self, request: PhoneResendRequest) -> PhoneResendResponse:
        """Resend OTP to phone number."""
        phone = normalize_phone(request.phone_number)
        await self.supabase.resend_phone_otp(phone)
        return PhoneResendResponse(status="otp_resent", retry_after_seconds=60)
