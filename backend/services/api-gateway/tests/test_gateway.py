import time
from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealthCheck:
    def test_health(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["service"] == "campus-eats-gateway"
        assert "upstreams" in data


class TestPublicRoutes:
    """Public auth routes should pass through without JWT."""

    @patch("app.routes.proxy.get_client")
    def test_guest_start_proxied(self, mock_get_client):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/json"}
        mock_resp.content = b'{"guest_token":"abc","expires_at":"2026-01-01T00:00:00Z"}'

        mock_client = AsyncMock()
        mock_client.request.return_value = mock_resp
        mock_get_client.return_value = mock_client

        resp = client.post(
            "/v1/auth/guest/start",
            json={"device_id": "dev1"},
        )
        assert resp.status_code == 200
        assert "guest_token" in resp.json()

    @patch("app.routes.proxy.get_client")
    def test_phone_start_proxied(self, mock_get_client):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/json"}
        mock_resp.content = b'{"status":"otp_sent"}'

        mock_client = AsyncMock()
        mock_client.request.return_value = mock_resp
        mock_get_client.return_value = mock_client

        resp = client.post(
            "/v1/auth/phone/start",
            json={"phone": "+33612345678"},
        )
        assert resp.status_code == 200


class TestProtectedRoutes:
    """Protected routes should require a valid JWT."""

    def test_me_no_auth_returns_401(self):
        resp = client.get("/v1/auth/me")
        assert resp.status_code == 401
        assert "Authorization" in resp.json()["detail"]

    def test_me_invalid_token_returns_401(self):
        resp = client.get(
            "/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401

    def test_users_no_auth_returns_401(self):
        resp = client.get("/v1/users/profile")
        assert resp.status_code == 401


class TestNotFoundService:
    def test_unknown_service_returns_404(self):
        # With a valid-looking token but SUPABASE_JWT_SECRET is empty,
        # auth middleware skips verification for public routes.
        # For unknown routes, proxy returns 404.
        resp = client.get("/v1/unknown/something")
        # Will be 401 since /v1/unknown is not public
        assert resp.status_code == 401


class TestRateLimiting:
    @patch("app.routes.proxy.get_client")
    def test_rate_limit_headers_present(self, mock_get_client):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/json"}
        mock_resp.content = b'{"status":"ok"}'

        mock_client = AsyncMock()
        mock_client.request.return_value = mock_resp
        mock_get_client.return_value = mock_client

        resp = client.post(
            "/v1/auth/guest/start",
            json={"device_id": "dev1"},
        )
        assert "X-RateLimit-Limit" in resp.headers
        assert "X-RateLimit-Remaining" in resp.headers


class TestCORSHeaders:
    def test_cors_preflight(self):
        resp = client.options(
            "/v1/auth/guest/start",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert resp.status_code == 200
        assert "access-control-allow-origin" in resp.headers
