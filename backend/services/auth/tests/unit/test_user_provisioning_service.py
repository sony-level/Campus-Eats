import uuid
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from app.services.user_provisioning_service import (UserProvisioningError,
                                                    UserProvisioningService)


class TestUserProvisioningService:
    @pytest.mark.asyncio
    async def test_ensure_profile_exists_success(self):
        service = UserProvisioningService(base_url="http://localhost:8002")
        user_id = uuid.uuid4()

        from unittest.mock import MagicMock
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.json.return_value = {"provisioned": True, "user_id": str(user_id)}

        with patch("app.services.user_provisioning_service.httpx.AsyncClient") as MockClient:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_resp
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_client

            result = await service.ensure_profile_exists(
                supabase_user_id=user_id, email="test@example.com", provider="email"
            )
            assert result["provisioned"] is True

    @pytest.mark.asyncio
    async def test_ensure_profile_exists_failure_returns_false(self):
        service = UserProvisioningService(base_url="http://localhost:8002")
        user_id = uuid.uuid4()

        mock_resp = AsyncMock()
        mock_resp.status_code = 500
        mock_resp.json.return_value = {"error": "Internal server error"}

        with patch("app.services.user_provisioning_service.httpx.AsyncClient") as MockClient:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_resp
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_client

            result = await service.ensure_profile_exists(
                supabase_user_id=user_id, email="test@example.com"
            )
            assert result["provisioned"] is False

    @pytest.mark.asyncio
    async def test_ensure_profile_exists_network_error(self):
        service = UserProvisioningService(base_url="http://localhost:8002")
        user_id = uuid.uuid4()

        with patch("app.services.user_provisioning_service.httpx.AsyncClient") as MockClient:
            mock_client = AsyncMock()
            mock_client.post.side_effect = httpx.RequestError("Connection refused")
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = mock_client

            with pytest.raises(UserProvisioningError):
                await service.ensure_profile_exists(
                    supabase_user_id=user_id, phone="+33612345678"
                )
