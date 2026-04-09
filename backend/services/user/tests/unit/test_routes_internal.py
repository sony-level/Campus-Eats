from tests.conftest import TEST_USER_ID


class TestRoutesInternal:
    def test_provision_success(self, client):
        resp = client.post("/v1/internal/users/provision", json={
            "auth_user_id": str(TEST_USER_ID),
            "login_method": "email",
            "email": "newuser@example.com",
            "display_name_hint": "New User",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["created"] is True
        assert data["profile"]["id"] == str(TEST_USER_ID)
        assert data["profile"]["display_name"] == "New User"

    def test_provision_idempotent(self, client):
        payload = {
            "auth_user_id": str(TEST_USER_ID),
            "login_method": "email",
            "email": "same@example.com",
        }
        first = client.post("/v1/internal/users/provision", json=payload)
        second = client.post("/v1/internal/users/provision", json=payload)
        assert first.status_code == 200
        assert second.status_code == 200
        assert first.json()["created"] is True
        assert second.json()["created"] is False
        assert first.json()["profile"]["id"] == second.json()["profile"]["id"]

    def test_provision_invalid_payload(self, client):
        resp = client.post("/v1/internal/users/provision", json={
            "login_method": "email",
            # missing auth_user_id
        })
        assert resp.status_code == 422

    def test_get_internal_profile(self, client, provisioned_user):
        resp = client.get(f"/v1/internal/users/{TEST_USER_ID}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(TEST_USER_ID)
        # Internal response includes all fields
        assert "onboarding_completed" in data

    def test_get_internal_profile_not_found(self, client):
        fake_id = "99999999-0000-0000-0000-000000000000"
        resp = client.get(f"/v1/internal/users/{fake_id}")
        assert resp.status_code == 404
