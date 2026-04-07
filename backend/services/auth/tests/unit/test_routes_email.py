class TestEmailRoutes:
    def test_register(self, client):
        resp = client.post("/v1/auth/email/register", json={
            "email": "newuser@example.com",
            "password": "securepass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "supabase_user_id" in data
        assert data["email"] == "newuser@example.com"

    def test_register_invalid_email(self, client):
        resp = client.post("/v1/auth/email/register", json={
            "email": "not-an-email",
            "password": "securepass123",
        })
        assert resp.status_code == 422

    def test_register_short_password(self, client):
        resp = client.post("/v1/auth/email/register", json={
            "email": "user@example.com",
            "password": "short",
        })
        assert resp.status_code == 422

    def test_login(self, client):
        resp = client.post("/v1/auth/email/login", json={
            "email": "user@example.com",
            "password": "securepass123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_forgot_password_always_ok(self, client):
        resp = client.post("/v1/auth/email/forgot-password", json={
            "email": "unknown@example.com",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_reset_password(self, client):
        resp = client.post("/v1/auth/email/reset-password", json={
            "reset_token": "valid-recovery-token",
            "new_password": "newsecurepass123",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "password_reset_successful"
