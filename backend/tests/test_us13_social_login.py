"""US13: Social Media Third-Party Login (Google)."""
import io
import json
import urllib.error

import pytest

from models import SocialAccount, User
from routes import social


@pytest.fixture
def google(monkeypatch):
    """Pretend Google validated the token. Returns a dict the test can edit."""
    profile = {"sub": "g-123", "email": "ada@example.com", "name": "Ada Lovelace"}

    def fake_verify(credential):
        if credential == "bad":
            raise social.SocialAuthError("Google rejected this sign-in. Please try again.")
        return dict(profile)

    monkeypatch.setitem(social.PROVIDERS, "google", fake_verify)
    return profile


class TestUS13SocialLogin:

    def test_first_google_login_creates_an_account(self, client, google):
        r = client.post("/api/auth/social/google", json={"credential": "good"})

        assert r.status_code == 201
        body = r.get_json()
        assert body["created"] is True
        assert body["user"]["email"] == "ada@example.com" and body["user"]["name"] == "Ada Lovelace"
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['token']}"})
        assert me.status_code == 200

    def test_returning_google_user_gets_the_same_account(self, client, google):
        first = client.post("/api/auth/social/google", json={"credential": "good"}).get_json()
        second = client.post("/api/auth/social/google", json={"credential": "good"})

        assert second.status_code == 200
        assert second.get_json()["user"]["id"] == first["user"]["id"]
        assert second.get_json()["created"] is False
        assert User.query.count() == 1 and SocialAccount.query.count() == 1

    def test_verified_email_links_to_an_existing_password_account(self, client, register, google):
        _, existing = register("Ada", email="ada@example.com")

        r = client.post("/api/auth/social/google", json={"credential": "good"})

        assert r.status_code == 200
        assert r.get_json()["user"]["id"] == existing["id"]
        assert User.query.count() == 1

    def test_invalid_credential_is_rejected(self, client, google):
        assert client.post("/api/auth/social/google", json={"credential": "bad"}).status_code == 401
        assert client.post("/api/auth/social/google", json={}).status_code == 400
        assert User.query.count() == 0

    def test_unknown_provider_is_a_404(self, client):
        assert client.post("/api/auth/social/myspace", json={"credential": "x"}).status_code == 404

    def test_social_user_can_set_a_password_with_forgot_password(self, client, google):
        client.post("/api/auth/social/google", json={"credential": "good"})
        assert client.post("/api/auth/login", json={"email": "ada@example.com", "password": "anything1"}).status_code == 401

        client.post("/api/auth/forgot-password", json={"email": "ada@example.com"})
        from mailer import OUTBOX
        token = OUTBOX[-1]["body"].split("token=")[1].split()[0]
        assert client.post("/api/auth/reset-password", json={"token": token, "password": "Newpass123"}).status_code == 200
        assert client.post("/api/auth/login", json={"email": "ada@example.com", "password": "Newpass123"}).status_code == 200

    def test_providers_endpoint_reflects_configuration(self, client, monkeypatch):
        monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
        assert client.get("/api/auth/providers").get_json()["google"] == {"enabled": False, "client_id": None}

        monkeypatch.setenv("GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
        assert client.get("/api/auth/providers").get_json()["google"] == {
            "enabled": True, "client_id": "abc.apps.googleusercontent.com"}

    def test_unconfigured_server_refuses_google_login(self, client, monkeypatch):
        monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)

        r = client.post("/api/auth/social/google", json={"credential": "whatever"})

        assert r.status_code == 401 and "not configured" in r.get_json()["error"]


class _FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestGoogleTokenVerification:
    """verify_google_token talks to Google's tokeninfo endpoint; stub the network."""

    def _patch(self, monkeypatch, info=None, error=None):
        monkeypatch.setenv("GOOGLE_CLIENT_ID", "my-client")

        def fake_urlopen(url, timeout=0, context=None):
            if error:
                raise error
            return _FakeResponse(json.dumps(info).encode())

        monkeypatch.setattr(social.urllib.request, "urlopen", fake_urlopen)

    def _info(self, **overrides):
        info = {"aud": "my-client", "iss": "https://accounts.google.com", "sub": "42",
                "email": "Ada@Example.com", "email_verified": "true", "name": "Ada"}
        info.update(overrides)
        return info

    def test_valid_token_returns_a_normalised_profile(self, monkeypatch):
        self._patch(monkeypatch, self._info())

        assert social.verify_google_token("tok") == {"sub": "42", "email": "ada@example.com", "name": "Ada"}

    @pytest.mark.parametrize("override", [
        {"aud": "someone-else"},
        {"iss": "https://evil.example"},
        {"email_verified": "false"},
    ])
    def test_tokens_that_fail_checks_are_rejected(self, monkeypatch, override):
        self._patch(monkeypatch, self._info(**override))

        with pytest.raises(social.SocialAuthError):
            social.verify_google_token("tok")

    def test_google_http_error_is_reported(self, monkeypatch):
        err = urllib.error.HTTPError("u", 400, "Bad Request", {}, None)
        self._patch(monkeypatch, error=err)

        with pytest.raises(social.SocialAuthError):
            social.verify_google_token("tok")
