import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Ensure app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Set test env before importing app
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_auth.db"
os.environ["SUPABASE_URL"] = "https://test.supabase.co"
os.environ["SUPABASE_ANON_KEY"] = "test-anon-key"
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "test-service-role-key"
os.environ["USER_SERVICE_BASE_URL"] = "http://localhost:8002"

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services.supabase_auth_client import SupabaseAuthClient
from app.services.user_provisioning_service import UserProvisioningService

# SQLite test engine
test_engine = create_engine("sqlite:///./test_auth.db", connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_db():
    """Create all tables before each test, drop after."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def mock_supabase() -> SupabaseAuthClient:
    client = MagicMock(spec=SupabaseAuthClient)
    # Make all async methods return AsyncMock
    client.start_phone_auth = AsyncMock(return_value={})
    client.verify_phone_otp = AsyncMock(return_value={
        "user": {
            "id": str(uuid.uuid4()),
            "created_at": "2026-01-01T00:00:00Z",
            "last_sign_in_at": "2026-01-01T00:00:00Z",
            "phone": "+33612345678",
        },
        "session": {
            "access_token": "test-access-token",
            "refresh_token": "test-refresh-token",
            "expires_in": 3600,
        },
    })
    client.resend_phone_otp = AsyncMock(return_value={})
    client.start_google_auth = AsyncMock(return_value={"url": "https://accounts.google.com/o/oauth2/auth?..."})
    client.exchange_code_for_session = AsyncMock(return_value={
        "user": {
            "id": str(uuid.uuid4()),
            "email": "test@gmail.com",
            "created_at": "2026-01-01T00:00:00Z",
            "last_sign_in_at": "2026-01-01T00:00:00Z",
            "identities": [{"provider": "google", "id": "google-id"}],
        },
        "session": {
            "access_token": "google-access-token",
            "refresh_token": "google-refresh-token",
            "expires_in": 3600,
        },
    })
    client.register_email = AsyncMock(return_value={
        "user": {
            "id": str(uuid.uuid4()),
            "email": "user@example.com",
            "email_confirmed_at": None,
        },
    })
    client.login_email = AsyncMock(return_value={
        "user": {
            "id": str(uuid.uuid4()),
            "email": "user@example.com",
        },
        "access_token": "email-access-token",
        "refresh_token": "email-refresh-token",
        "expires_in": 3600,
    })
    client.forgot_password = AsyncMock(return_value={"status": "ok"})
    client.reset_password = AsyncMock(return_value={"id": str(uuid.uuid4())})
    client.refresh_session = AsyncMock(return_value={
        "user": {"id": str(uuid.uuid4())},
        "access_token": "new-access-token",
        "refresh_token": "new-refresh-token",
        "expires_in": 3600,
    })
    client.logout = AsyncMock(return_value=None)
    client.logout_all = AsyncMock(return_value=None)
    client.get_user = AsyncMock(return_value={
        "id": str(uuid.uuid4()),
        "email": "user@example.com",
        "phone": "+33612345678",
        "identities": [{"provider": "phone", "id": "phone-id"}],
    })
    return client


@pytest.fixture
def mock_user_provisioning() -> UserProvisioningService:
    service = MagicMock(spec=UserProvisioningService)
    service.ensure_profile_exists = AsyncMock(return_value={"provisioned": True})
    return service


@pytest.fixture
def client(db_session, mock_supabase, mock_user_provisioning) -> TestClient:
    """TestClient with overridden dependencies."""
    from app.api.deps import (
        get_db,
        get_supabase_client,
        get_user_provisioning,
    )

    def override_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_supabase_client] = lambda: mock_supabase
    app.dependency_overrides[get_user_provisioning] = lambda: mock_user_provisioning

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
