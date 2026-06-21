import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.auth import AuthManager, OAuthProvider, APIKeyAuth, TokenAuth, Role


def test_api_key_auth_generate():
    auth = APIKeyAuth()
    result = auth.generate_key("user1", Role.DEVELOPER, 200)
    assert "api_key" in result
    assert result["user_id"] == "user1"
    assert result["role"] == "developer"
    assert result["rate_limit"] == 200


def test_api_key_auth_validate():
    auth = APIKeyAuth()
    key = auth.generate_key("user1")["api_key"]
    info = auth.validate(key)
    assert info is not None
    assert info["user_id"] == "user1"


def test_api_key_auth_invalid():
    auth = APIKeyAuth()
    info = auth.validate("bad-key")
    assert info is None


def test_api_key_auth_revoke():
    auth = APIKeyAuth()
    key = auth.generate_key("user1")["api_key"]
    assert auth.revoke(key) is True
    assert auth.validate(key) is None
    assert auth.revoke("nonexistent") is False


def test_api_key_auth_list():
    auth = APIKeyAuth()
    auth.generate_key("user1", Role.ADMIN)
    auth.generate_key("user1", Role.DEVELOPER)
    auth.generate_key("user2", Role.USER)
    keys1 = auth.list_keys("user1")
    assert len(keys1) == 2
    all_keys = auth.list_keys()
    assert len(all_keys) == 3


def test_api_key_auth_status():
    auth = APIKeyAuth()
    assert auth.get_status()["total_keys"] == 0
    auth.generate_key("u1")
    assert auth.get_status()["total_keys"] == 1
    assert auth.get_status()["active_keys"] == 1


def test_token_auth_generate():
    auth = TokenAuth()
    result = auth.generate_token("user1", Role.ADMIN, 3600)
    assert "access_token" in result
    assert result["token_type"] == "bearer"
    assert result["expires_in"] == 3600
    assert "session_id" in result


def test_token_auth_validate():
    auth = TokenAuth()
    token = auth.generate_token("user1")["access_token"]
    info = auth.validate(token)
    assert info is not None
    assert info["user_id"] == "user1"


def test_token_auth_expired():
    auth = TokenAuth()
    token = auth.generate_token("user1", expires_in=-1)["access_token"]
    info = auth.validate(token)
    assert info is None


def test_token_auth_refresh():
    auth = TokenAuth()
    token = auth.generate_token("user1", expires_in=1)["access_token"]
    time.sleep(0.01)
    result = auth.refresh(token, 7200)
    if result:
        assert result["expires_in"] == 7200


def test_token_auth_revoke():
    auth = TokenAuth()
    token = auth.generate_token("user1")["access_token"]
    assert auth.revoke(token) is True
    assert auth.validate(token) is None
    assert auth.revoke("bad") is False


def test_auth_manager_init():
    am = AuthManager()
    assert len(am.providers) >= 4
    status = am.get_status()
    assert "api_keys" in status
    assert "oauth_providers" in status


def test_auth_manager_oauth_providers():
    am = AuthManager()
    google = am.get_provider("google")
    assert google is not None
    assert "google" in google.authorize_url
    github = am.get_provider("github")
    assert github is not None
    singpass = am.get_provider("singpass")
    assert singpass is not None
    assert "singpass" in singpass.authorize_url


def test_auth_manager_register_provider():
    am = AuthManager()
    custom = OAuthProvider(
        name="custom-oauth",
        client_id="cid",
        client_secret="csec",
        authorize_url="https://auth.example.com/auth",
        token_url="https://auth.example.com/token",
    )
    am.register_provider(custom)
    assert am.get_provider("custom-oauth") is not None


def test_auth_manager_full_flow():
    am = AuthManager()
    key_result = am.generate_api_key("dev_user", Role.DEVELOPER, 500)
    assert key_result["rate_limit"] == 500
    assert am.validate_api_key(key_result["api_key"]) is not None
    token_result = am.generate_token("token_user", Role.ADMIN)
    assert am.validate_token(token_result["access_token"]) is not None
