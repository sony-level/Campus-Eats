from tests.conftest import TEST_USER_ID


class TestRoutesMe:
    def test_get_me_success(self, client, auth_headers, provisioned_user):
        resp = client.get("/v1/users/me", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(TEST_USER_ID)
        assert data["display_name"] == "Test User"

    def test_get_me_not_provisioned(self, client, auth_headers):
        resp = client.get("/v1/users/me", headers=auth_headers)
        assert resp.status_code == 404

    def test_get_me_unauthorized(self, client):
        resp = client.get("/v1/users/me")
        assert resp.status_code == 401

    def test_patch_me_success(self, client, auth_headers, provisioned_user):
        resp = client.patch("/v1/users/me", headers=auth_headers, json={
            "display_name": "Updated Name",
            "bio": "Hello world",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["display_name"] == "Updated Name"
        assert data["bio"] == "Hello world"

    def test_patch_me_username(self, client, auth_headers, provisioned_user):
        resp = client.patch("/v1/users/me", headers=auth_headers, json={
            "username": "new_username",
        })
        assert resp.status_code == 200
        assert resp.json()["username"] == "new_username"

    def test_patch_me_invalid_username(self, client, auth_headers, provisioned_user):
        resp = client.patch("/v1/users/me", headers=auth_headers, json={
            "username": "AB",  # too short
        })
        assert resp.status_code == 422

    def test_patch_me_duplicate_username(self, client, auth_headers, provisioned_user, other_provisioned_user):
        other_username = other_provisioned_user["username"]
        resp = client.patch("/v1/users/me", headers=auth_headers, json={
            "username": other_username,
        })
        assert resp.status_code == 409
