import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core.config import settings
from ..repositories.auth_attempt_log_repository import AuthAttemptLogRepository
from ..repositories.device_session_repository import DeviceSessionRepository
from ..schemas.common import TokenResponse
from ..schemas.google import (
    GoogleExchangeRequest,
    GoogleStartRequest,
    GoogleStartResponse,
)
from .outbox_service import OutboxService
from .resume_action_service import ResumeActionService
from .supabase_auth_client import SupabaseAuthClient, SupabaseAuthError
from .user_provisioning_service import UserProvisioningService

logger = logging.getLogger(settings.APP_NAME)


class GoogleAuthService:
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
        request: GoogleStartRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> GoogleStartResponse:
        """Start Google OAuth flow through Supabase."""
        try:
            result = await self.supabase.start_google_auth(request.redirect_to)
            self.log_repo.create(
                identifier="google",
                method="google",
                stage="start",
                status="success",
                ip_address=ip_address,
                user_agent=user_agent,
            )
        except SupabaseAuthError as e:
            self.log_repo.create(
                identifier="google",
                method="google",
                stage="start",
                status="failure",
                ip_address=ip_address,
                user_agent=user_agent,
                failure_reason=e.message,
            )
            raise

        return GoogleStartResponse(
            provider="google",
            auth_url=result.get("url", ""),
        )

    async def exchange(
        self,
        request: GoogleExchangeRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        """Exchange Google auth code for an application session."""
        try:
            result = await self.supabase.exchange_code_for_session(
                auth_code=request.auth_code,
                code_verifier=request.code_verifier,
            )
        except SupabaseAuthError as e:
            self.log_repo.create(
                identifier="google",
                method="google",
                stage="exchange",
                status="failure",
                ip_address=ip_address,
                user_agent=user_agent,
                failure_reason=e.message,
            )
            raise

        user_data = result.get("user", {})
        supabase_user_id = UUID(user_data.get("id"))
        is_new = user_data.get("created_at") == user_data.get("last_sign_in_at")
        email = user_data.get("email")

        self.log_repo.create(
            identifier="google",
            method="google",
            stage="exchange",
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
        if is_new:
            try:
                await self.user_provisioning.ensure_profile_exists(
                    supabase_user_id=supabase_user_id,
                    email=email,
                    provider="google",
                )
                profile_provisioned = True
            except Exception:
                logger.warning(f"User provisioning failed for {supabase_user_id}")

        event_type = "user_registered" if is_new else "user_authenticated"
        self.outbox.emit(event_type, supabase_user_id, {"method": "google"})

        if is_new and request.guest_token:
            self.outbox.emit("guest_converted", supabase_user_id, {"guest_token": request.guest_token})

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
