from tests.conftest import OTHER_USER_ID, TEST_USER_ID


class TestRoutesPublic:
    def test_get_public_profile_by_id(self, client, provisioned_user):
        resp = client.get(f"/v1/users/{TEST_USER_ID}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(TEST_USER_ID)
        # Public response should not include onboarding_completed
        assert "onboarding_completed" not in data

    def test_get_public_profile_not_found(self, client):
        fake_id = "99999999-0000-0000-0000-000000000000"
        resp = client.get(f"/v1/users/{fake_id}")
        assert resp.status_code == 404

    def test_get_public_profile_by_username(self, client, provisioned_user):
        username = provisioned_user["username"]
        resp = client.get(f"/v1/users/by-username/{username}")
        assert resp.status_code == 200
        assert resp.json()["username"] == username

    def test_get_public_profile_by_username_not_found(self, client):
        resp = client.get("/v1/users/by-username/nonexistent_user")
        assert resp.status_code == 404

    def test_private_profile_hidden(self, client, auth_headers, provisioned_user):
        # Make profile private
        client.patch("/v1/users/me", headers=auth_headers, json={"is_public": False})
        # Access from another user (no auth header = anonymous)
        resp = client.get(f"/v1/users/{TEST_USER_ID}")
        assert resp.status_code == 404

    def test_private_profile_visible_to_self(self, client, auth_headers, provisioned_user):
        # Make profile private
        client.patch("/v1/users/me", headers=auth_headers, json={"is_public": False})
        # Access as self
        resp = client.get(f"/v1/users/{TEST_USER_ID}", headers=auth_headers)
        assert resp.status_code == 200
