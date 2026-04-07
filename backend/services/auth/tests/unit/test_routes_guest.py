class TestGuestRoutes:
    def test_start_guest_session(self, client):
        resp = client.post("/v1/auth/guest/start", json={
            "device_id": "test-device",
            "device_platform": "android",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "guest_token" in data
        assert "guest_session_id" in data
        assert "expires_at" in data

    def test_start_guest_session_minimal(self, client):
        resp = client.post("/v1/auth/guest/start", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert "guest_token" in data

    def test_start_guest_session_with_resume_action(self, client):
        resp = client.post("/v1/auth/guest/start", json={
            "resume_action": {"type": "add_to_cart", "item_id": "burger-1"},
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "guest_token" in data
