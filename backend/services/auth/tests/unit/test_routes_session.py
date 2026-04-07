class TestSessionRoutes:
    def test_refresh(self, client):
        resp = client.post("/v1/auth/refresh", json={
            "refresh_token": "valid-refresh-token",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_logout(self, client):
        resp = client.post(
            "/v1/auth/logout",
            json={},
            headers={"Authorization": "Bearer valid-access-token"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "logged_out"

    def test_logout_no_auth(self, client):
        resp = client.post("/v1/auth/logout", json={})
        assert resp.status_code == 401

    def test_logout_all(self, client):
        resp = client.post(
            "/v1/auth/logout-all",
            headers={"Authorization": "Bearer valid-access-token"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "all_sessions_revoked"
        assert "revoked_sessions_count" in data

    def test_me(self, client):
        resp = client.get(
            "/v1/auth/me",
            headers={"Authorization": "Bearer valid-access-token"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "supabase_user_id" in data
        assert "primary_method" in data
        assert data["is_guest"] is False

    def test_me_no_auth(self, client):
        resp = client.get("/v1/auth/me")
        assert resp.status_code == 401
