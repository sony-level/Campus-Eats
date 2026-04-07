import logging
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..core.config import settings
from ..repositories.device_session_repository import DeviceSessionRepository
from ..schemas.common import StatusResponse
from ..schemas.session import (
    LogoutAllResponse,
    LogoutRequest,
    MeResponse,
    RefreshRequest,
    RefreshResponse,
)
from .outbox_service import OutboxService
from .supabase_auth_client import SupabaseAuthClient, SupabaseAuthError

logger = logging.getLogger(settings.APP_NAME)


class SessionService:
    def __init__(self, db: Session, supabase: SupabaseAuthClient):
        self.db = db
        self.supabase = supabase
        self.device_repo = DeviceSessionRepository(db)
        self.outbox = OutboxService(db)

    async def refresh(self, request: RefreshRequest) -> RefreshResponse:
        """Refresh session tokens via Supabase."""
        try:
            result = await self.supabase.refresh_session(request.refresh_token)
        except SupabaseAuthError as e:
            raise HTTPException(status_code=e.status_code, detail="Session refresh failed")

        # Update device last_seen
        user_data = result.get("user", {})
        user_id = user_data.get("id")
        if user_id and request.device_id:
            try:
                self.device_repo.upsert(
                    supabase_user_id=UUID(user_id),
                    device_id=request.device_id,
                )
            except Exception:
                pass  # Non-critical

        return RefreshResponse(
            access_token=result.get("access_token", ""),
            refresh_token=result.get("refresh_token", ""),
            token_type="bearer",
            expires_in=result.get("expires_in", 3600),
        )

    async def logout(
        self, request: LogoutRequest, access_token: str
    ) -> StatusResponse:
        """Revoke the current session."""
        try:
            await self.supabase.logout(access_token)
        except SupabaseAuthError:
            pass  # Best effort

        # Revoke device session if device_id provided
        if request.device_id:
            try:
                user = await self.supabase.get_user(access_token)
                user_id = UUID(user.get("id"))
                self.device_repo.revoke_by_device(user_id, request.device_id)
                self.outbox.emit("user_logged_out", user_id, {"device_id": request.device_id})
            except Exception:
                pass

        return StatusResponse(status="logged_out")

    async def logout_all(self, access_token: str) -> LogoutAllResponse:
        """Revoke all sessions for the current user."""
        try:
            user = await self.supabase.get_user(access_token)
        except SupabaseAuthError as e:
            raise HTTPException(status_code=e.status_code, detail="Authentication required")

        user_id = UUID(user.get("id"))

        try:
            await self.supabase.logout_all(access_token)
        except SupabaseAuthError:
            pass  # Best effort

        revoked_count = self.device_repo.revoke_all(user_id)
        self.outbox.emit("user_logged_out", user_id, {"scope": "all"})

        return LogoutAllResponse(
            status="all_sessions_revoked",
            revoked_sessions_count=revoked_count,
        )

    async def get_me(self, access_token: str) -> MeResponse:
        """Return the current user's auth context."""
        try:
            user = await self.supabase.get_user(access_token)
        except SupabaseAuthError as e:
            raise HTTPException(status_code=e.status_code, detail="Authentication required")

        identities = user.get("identities", [])
        identity_list = [
            {"provider": i.get("provider"), "identity_id": i.get("id")}
            for i in identities
        ]

        # Determine primary method
        primary_method = None
        if user.get("phone"):
            primary_method = "phone"
        elif any(i.get("provider") == "google" for i in identities):
            primary_method = "google"
        elif user.get("email"):
            primary_method = "email"

        return MeResponse(
            supabase_user_id=UUID(user.get("id")),
            identities=identity_list,
            primary_method=primary_method,
            is_guest=False,
            profile_status="active",
        )
