class TestPhoneRoutes:
    def test_phone_start(self, client):
        resp = client.post("/v1/auth/phone/start", json={
            "phone_number": "+33612345678",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "otp_sent"
        assert data["channel"] == "sms"
        assert "masked_destination" in data

    def test_phone_start_invalid_phone(self, client):
        resp = client.post("/v1/auth/phone/start", json={
            "phone_number": "123",
        })
        assert resp.status_code == 422

    def test_phone_verify(self, client):
        resp = client.post("/v1/auth/phone/verify", json={
            "phone_number": "+33612345678",
            "otp_code": "123456",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "supabase_user_id" in data

    def test_phone_verify_missing_otp(self, client):
        resp = client.post("/v1/auth/phone/verify", json={
            "phone_number": "+33612345678",
        })
        assert resp.status_code == 422

    def test_phone_resend(self, client):
        resp = client.post("/v1/auth/phone/resend", json={
            "phone_number": "+33612345678",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "otp_resent"
