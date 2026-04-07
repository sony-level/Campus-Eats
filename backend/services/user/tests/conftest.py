import os
import sys
import uuid
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Ensure app is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Set test env before importing app
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_user.db"
os.environ["ENVIRONMENT"] = "test"

from app.db.base import Base
from app.db.session import get_db
from app.main import app

# SQLite test engine
test_engine = create_engine("sqlite:///./test_user.db", connect_args={"check_same_thread": False})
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


TEST_USER_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
OTHER_USER_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


@pytest.fixture
def client(db_session) -> TestClient:
    """TestClient with overridden DB dependency."""

    def override_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict:
    """Headers simulating an authenticated user (gateway injects X-User-Id)."""
    return {"X-User-Id": str(TEST_USER_ID)}


@pytest.fixture
def other_auth_headers() -> dict:
    return {"X-User-Id": str(OTHER_USER_ID)}


@pytest.fixture
def provisioned_user(client, auth_headers) -> dict:
    """Provision a test user and return the profile."""
    resp = client.post("/v1/internal/users/provision", json={
        "auth_user_id": str(TEST_USER_ID),
        "login_method": "email",
        "email": "testuser@example.com",
        "display_name_hint": "Test User",
    })
    assert resp.status_code == 200
    return resp.json()["profile"]


@pytest.fixture
def other_provisioned_user(client) -> dict:
    """Provision a second test user."""
    resp = client.post("/v1/internal/users/provision", json={
        "auth_user_id": str(OTHER_USER_ID),
        "login_method": "phone",
        "phone_number": "+33612345678",
    })
    assert resp.status_code == 200
    return resp.json()["profile"]
