import logging
from typing import Any, Optional

import httpx

from ..core.config import settings

logger = logging.getLogger(settings.APP_NAME)


class SupabaseAuthError(Exception):
    """Raised when a Supabase Auth API call fails."""

    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class SupabaseAuthClient:
    """Abstraction over the Supabase Auth REST API. Easily mockable for tests."""

    def __init__(
        self,
        url: Optional[str] = None,
        anon_key: Optional[str] = None,
        service_role_key: Optional[str] = None,
    ):
        self.url = (url or settings.SUPABASE_URL).rstrip("/")
        self.anon_key = anon_key or settings.SUPABASE_ANON_KEY
        self.service_role_key = service_role_key or settings.SUPABASE_SERVICE_ROLE_KEY
        self.auth_url = f"{self.url}/auth/v1"

    def _headers(self, use_service_role: bool = False) -> dict[str, str]:
        key = self.service_role_key if use_service_role else self.anon_key
        return {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    def _handle_error(self, response: httpx.Response, context: str) -> None:
        if response.status_code >= 400:
            try:
                body = response.json()
                msg = body.get("error_description") or body.get("msg") or body.get("message", "Unknown error")
            except Exception:
                msg = response.text or "Unknown error"
            logger.warning(f"Supabase {context} failed: {msg}")
            raise SupabaseAuthError(message=msg, status_code=response.status_code)

    # ── Phone Auth ──────────────────────────────────────────────

    async def start_phone_auth(self, phone: str) -> dict[str, Any]:
        """Send OTP to phone number via Supabase."""
        logger.info(f"Sending OTP to phone: {phone[:4]}***{phone[-2:]}")
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/otp",
                headers=self._headers(),
                json={"phone": phone},
            )
        logger.info(f"Supabase OTP response: status={resp.status_code} body={resp.text[:200] if resp.text else 'empty'}")
        self._handle_error(resp, "phone_otp_start")
        return resp.json() if resp.text else {"message_id": None}

    async def verify_phone_otp(self, phone: str, otp_code: str) -> dict[str, Any]:
        """Verify phone OTP and get session tokens."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/verify",
                headers=self._headers(),
                json={"phone": phone, "token": otp_code, "type": "sms"},
            )
        self._handle_error(resp, "phone_otp_verify")
        return resp.json()

    async def resend_phone_otp(self, phone: str) -> dict[str, Any]:
        """Resend OTP to phone."""
        logger.info(f"Resending OTP to phone: {phone[:4]}***{phone[-2:]}")
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/otp",
                headers=self._headers(),
                json={"phone": phone},
            )
        logger.info(f"Supabase resend response: status={resp.status_code} body={resp.text[:200] if resp.text else 'empty'}")
        self._handle_error(resp, "phone_otp_resend")
        return resp.json() if resp.text else {}

    # ── Google Auth ─────────────────────────────────────────────

    async def start_google_auth(self, redirect_to: str) -> dict[str, Any]:
        """Get Google OAuth URL from Supabase."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.auth_url}/authorize",
                headers=self._headers(),
                params={"provider": "google", "redirect_to": redirect_to},
                follow_redirects=False,
            )
        if resp.status_code in (302, 303):
            return {"url": str(resp.headers.get("location", ""))}
        self._handle_error(resp, "google_start")
        return resp.json()

    async def exchange_code_for_session(
        self, auth_code: str, code_verifier: Optional[str] = None
    ) -> dict[str, Any]:
        """Exchange OAuth code for session tokens."""
        payload: dict[str, Any] = {"auth_code": auth_code}
        if code_verifier:
            payload["code_verifier"] = code_verifier
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/token?grant_type=pkce",
                headers=self._headers(),
                json=payload,
            )
        self._handle_error(resp, "google_exchange")
        return resp.json()

    # ── Email / Password Auth ──────────────────────────────────

    async def register_email(self, email: str, password: str) -> dict[str, Any]:
        """Register a new user via email/password through Supabase."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/signup",
                headers=self._headers(),
                json={"email": email, "password": password},
            )
        self._handle_error(resp, "email_register")
        return resp.json()

    async def login_email(self, email: str, password: str) -> dict[str, Any]:
        """Login with email/password through Supabase."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/token?grant_type=password",
                headers=self._headers(),
                json={"email": email, "password": password},
            )
        self._handle_error(resp, "email_login")
        return resp.json()

    async def forgot_password(self, email: str) -> dict[str, Any]:
        """Request password reset email."""
        redirect = settings.SUPABASE_REDIRECT_URL
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/recover",
                headers=self._headers(),
                json={"email": email, "redirect_to": redirect},
            )
        # Always return success to avoid leaking email existence
        return {"status": "ok"}

    async def reset_password(
        self, access_token: str, new_password: str
    ) -> dict[str, Any]:
        """Update password using a recovery access token."""
        headers = self._headers()
        headers["Authorization"] = f"Bearer {access_token}"
        async with httpx.AsyncClient() as client:
            resp = await client.put(
                f"{self.auth_url}/user",
                headers=headers,
                json={"password": new_password},
            )
        self._handle_error(resp, "reset_password")
        return resp.json()

    # ── Session Management ─────────────────────────────────────

    async def refresh_session(self, refresh_token: str) -> dict[str, Any]:
        """Refresh an access token."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/token?grant_type=refresh_token",
                headers=self._headers(),
                json={"refresh_token": refresh_token},
            )
        self._handle_error(resp, "refresh_session")
        return resp.json()

    async def logout(self, access_token: str) -> None:
        """Logout / revoke session."""
        headers = self._headers()
        headers["Authorization"] = f"Bearer {access_token}"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/logout",
                headers=headers,
            )
        # Supabase returns 204 on success
        if resp.status_code >= 400:
            self._handle_error(resp, "logout")

    async def get_user(self, access_token: str) -> dict[str, Any]:
        """Get the current authenticated user from Supabase."""
        headers = self._headers()
        headers["Authorization"] = f"Bearer {access_token}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.auth_url}/user",
                headers=headers,
            )
        self._handle_error(resp, "get_user")
        return resp.json()

    async def logout_all(self, access_token: str) -> None:
        """Logout from all sessions (scope=global)."""
        headers = self._headers()
        headers["Authorization"] = f"Bearer {access_token}"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.auth_url}/logout?scope=global",
                headers=headers,
            )
        if resp.status_code >= 400:
            self._handle_error(resp, "logout_all")
