from tests.conftest import TEST_USER_ID


class TestRoutesPreferences:
    def test_get_preferences_after_provisioning(self, client, auth_headers, provisioned_user):
        resp = client.get("/v1/users/me/preferences", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == str(TEST_USER_ID)
        assert data["notifications_enabled"] is True

    def test_get_preferences_not_provisioned(self, client, auth_headers):
        resp = client.get("/v1/users/me/preferences", headers=auth_headers)
        assert resp.status_code == 404

    def test_put_preferences_success(self, client, auth_headers, provisioned_user):
        resp = client.put("/v1/users/me/preferences", headers=auth_headers, json={
            "preferred_language": "fr",
            "notifications_enabled": False,
            "location_sharing_enabled": True,
            "favorite_food_tags": ["pizza", "tacos"],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["preferred_language"] == "fr"
        assert data["notifications_enabled"] is False
        assert data["favorite_food_tags"] == ["pizza", "tacos"]

    def test_put_preferences_upsert(self, client, auth_headers, provisioned_user):
        # First put
        client.put("/v1/users/me/preferences", headers=auth_headers, json={
            "preferred_language": "en",
        })
        # Second put (update)
        resp = client.put("/v1/users/me/preferences", headers=auth_headers, json={
            "preferred_language": "de",
        })
        assert resp.status_code == 200
        assert resp.json()["preferred_language"] == "de"

    def test_put_preferences_unauthorized(self, client):
        resp = client.put("/v1/users/me/preferences", json={
            "preferred_language": "en",
        })
        assert resp.status_code == 401
