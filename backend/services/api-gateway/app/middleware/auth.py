import logging
from typing import Optional

import jwt
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from ..core.config import settings

logger = logging.getLogger("gateway.auth")

# Routes that do NOT require authentication
PUBLIC_PATHS = [
    "/health",
    "/v1/auth/guest/start",
    "/v1/auth/phone/start",
    "/v1/auth/phone/verify",
    "/v1/auth/phone/resend",
    "/v1/auth/google/start",
    "/v1/auth/google/exchange",
    "/v1/auth/email/register",
    "/v1/auth/email/login",
    "/v1/auth/email/forgot-password",
    "/v1/auth/email/reset-password",
    "/v1/auth/refresh",
    # User public profiles (auth optional — user service handles visibility)
    "/v1/users/by-username",
    # Internal service-to-service routes
    "/v1/internal",
    "/docs",
    "/redoc",
    "/openapi.json",
]


def _is_public(path: str) -> bool:
    for p in PUBLIC_PATHS:
        if path == p or path.startswith(p + "/"):
            return True
    return False


def _decode_supabase_jwt(token: str) -> Optional[dict]:
    """Verify and decode a Supabase JWT."""
    secret = settings.SUPABASE_JWT_SECRET
    if not secret:
        logger.warning("SUPABASE_JWT_SECRET not set — skipping verification")
        return None
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.debug("JWT expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.debug(f"Invalid JWT: {e}")
        return None


class JWTAuthMiddleware(BaseHTTPMiddleware):
    """Validates Supabase JWT on protected routes and injects user info into headers."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        if _is_public(path):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing or invalid Authorization header"},
            )

        token = auth_header[7:]
        payload = _decode_supabase_jwt(token)
        if payload is None:
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or expired token"},
            )

        # Inject verified user info into forwarded headers
        request.state.user_id = payload.get("sub")
        request.state.user_role = payload.get("role", "authenticated")
        request.state.jwt_payload = payload

        return await call_next(request)
