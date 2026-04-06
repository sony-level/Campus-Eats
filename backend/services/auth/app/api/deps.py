from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session
from typing import Optional

from ..db.session import get_db
from ..services.supabase_auth_client import SupabaseAuthClient
from ..services.user_provisioning_service import UserProvisioningService
from ..services.guest_service import GuestService
from ..services.phone_auth_service import PhoneAuthService
from ..services.google_auth_service import GoogleAuthService
from ..services.email_auth_service import EmailAuthService
from ..services.session_service import SessionService


def get_supabase_client() -> SupabaseAuthClient:
    return SupabaseAuthClient()


def get_user_provisioning() -> UserProvisioningService:
    return UserProvisioningService()


def get_guest_service(db: Session = Depends(get_db)) -> GuestService:
    return GuestService(db)


def get_phone_service(
    db: Session = Depends(get_db),
    supabase: SupabaseAuthClient = Depends(get_supabase_client),
    user_prov: UserProvisioningService = Depends(get_user_provisioning),
) -> PhoneAuthService:
    return PhoneAuthService(db, supabase, user_prov)


def get_google_service(
    db: Session = Depends(get_db),
    supabase: SupabaseAuthClient = Depends(get_supabase_client),
    user_prov: UserProvisioningService = Depends(get_user_provisioning),
) -> GoogleAuthService:
    return GoogleAuthService(db, supabase, user_prov)


def get_email_service(
    db: Session = Depends(get_db),
    supabase: SupabaseAuthClient = Depends(get_supabase_client),
    user_prov: UserProvisioningService = Depends(get_user_provisioning),
) -> EmailAuthService:
    return EmailAuthService(db, supabase, user_prov)


def get_session_service(
    db: Session = Depends(get_db),
    supabase: SupabaseAuthClient = Depends(get_supabase_client),
) -> SessionService:
    return SessionService(db, supabase)


def get_access_token(authorization: Optional[str] = Header(None)) -> str:
    """Extract Bearer token from Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    return authorization[7:]


def get_client_ip(request: Request) -> Optional[str]:
    """Extract client IP from request."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def get_user_agent(request: Request) -> Optional[str]:
    return request.headers.get("user-agent")
