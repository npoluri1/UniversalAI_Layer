import os
import uuid
import time
import hmac
import hashlib
import secrets
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class Role(Enum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    USER = "user"
    READONLY = "readonly"


@dataclass
class OAuthProvider:
    name: str = ""
    client_id: str = ""
    client_secret: str = ""
    authorize_url: str = ""
    token_url: str = ""
    scopes: list = None

    def __post_init__(self):
        self.scopes = self.scopes or ["openid", "profile", "email"]


class APIKeyAuth:
    def __init__(self):
        self.keys: dict[str, dict] = {}

    def generate_key(self, user_id: str, role: Role = Role.USER, rate_limit: int = 100) -> dict:
        key = f"ual_{secrets.token_hex(24)}"
        self.keys[key] = {
            "user_id": user_id,
            "role": role.value,
            "rate_limit": rate_limit,
            "created_at": time.time(),
            "is_active": True,
        }
        return {"api_key": key, **self.keys[key]}

    def validate(self, api_key: str) -> Optional[dict]:
        key_info = self.keys.get(api_key)
        if key_info and key_info.get("is_active", False):
            return key_info
        return None

    def revoke(self, api_key: str) -> bool:
        if api_key in self.keys:
            self.keys[api_key]["is_active"] = False
            return True
        return False

    def list_keys(self, user_id: str = None) -> list[dict]:
        if user_id:
            return [{"key": k[:16] + "...", **v} for k, v in self.keys.items() if v["user_id"] == user_id]
        return [{"key": k[:16] + "...", **v} for k, v in self.keys.items()]

    def get_status(self) -> dict:
        return {"total_keys": len(self.keys), "active_keys": sum(1 for v in self.keys.values() if v["is_active"])}


class TokenAuth:
    def __init__(self):
        self.tokens: dict[str, dict] = {}
        self.sessions: dict[str, dict] = {}

    def generate_token(self, user_id: str, role: Role = Role.USER, expires_in: int = 3600) -> dict:
        token = secrets.token_urlsafe(48)
        session_id = str(uuid.uuid4())
        expires_at = time.time() + expires_in
        self.tokens[token] = {
            "user_id": user_id,
            "role": role.value,
            "session_id": session_id,
            "created_at": time.time(),
            "expires_at": expires_at,
        }
        self.sessions[session_id] = {"user_id": user_id, "token": token, "created_at": time.time(), "expires_at": expires_at}
        return {"access_token": token, "token_type": "bearer", "expires_in": expires_in, "session_id": session_id}

    def validate(self, token: str) -> Optional[dict]:
        token_info = self.tokens.get(token)
        if token_info and token_info["expires_at"] > time.time():
            return token_info
        return None

    def refresh(self, token: str, expires_in: int = 3600) -> Optional[dict]:
        token_info = self.validate(token)
        if token_info:
            self.tokens[token]["expires_at"] = time.time() + expires_in
            return {"access_token": token, "expires_in": expires_in}
        return None

    def revoke(self, token: str) -> bool:
        if token in self.tokens:
            del self.tokens[token]
            return True
        return False


class AuthManager:
    def __init__(self):
        self.api_key_auth = APIKeyAuth()
        self.token_auth = TokenAuth()
        self.providers: dict[str, OAuthProvider] = {}
        self._init_defaults()

    def _init_defaults(self):
        self.providers["google"] = OAuthProvider(
            name="google",
            client_id=os.environ.get("GOOGLE_CLIENT_ID", "simulated-google-client-id"),
            client_secret=os.environ.get("GOOGLE_CLIENT_SECRET", "simulated-secret"),
            authorize_url="https://accounts.google.com/o/oauth2/auth",
            token_url="https://oauth2.googleapis.com/token",
            scopes=["openid", "profile", "email"],
        )
        self.providers["github"] = OAuthProvider(
            name="github",
            client_id=os.environ.get("GITHUB_CLIENT_ID", "simulated-github-client-id"),
            client_secret=os.environ.get("GITHUB_CLIENT_SECRET", "simulated-secret"),
            authorize_url="https://github.com/login/oauth/authorize",
            token_url="https://github.com/login/oauth/access_token",
            scopes=["read:user", "user:email"],
        )
        self.providers["microsoft"] = OAuthProvider(
            name="microsoft",
            client_id=os.environ.get("AZURE_CLIENT_ID", "simulated-azure-client-id"),
            client_secret=os.environ.get("AZURE_CLIENT_SECRET", "simulated-secret"),
            authorize_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
            token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
            scopes=["openid", "profile", "email", "User.Read"],
        )
        self.providers["singpass"] = OAuthProvider(
            name="singpass",
            client_id=os.environ.get("SINGPASS_CLIENT_ID", "simulated-singpass-id"),
            client_secret=os.environ.get("SINGPASS_CLIENT_SECRET", "simulated-secret"),
            authorize_url="https://stg-id.singpass.gov.sg/auth",
            token_url="https://stg-id.singpass.gov.sg/token",
            scopes=["openid", "profile", "singpass-myinfo"],
        )

    def register_provider(self, provider: OAuthProvider):
        self.providers[provider.name] = provider

    def get_provider(self, name: str) -> Optional[OAuthProvider]:
        return self.providers.get(name)

    def generate_api_key(self, user_id: str, role: Role = Role.USER, rate_limit: int = 100) -> dict:
        return self.api_key_auth.generate_key(user_id, role, rate_limit)

    def validate_api_key(self, api_key: str) -> Optional[dict]:
        return self.api_key_auth.validate(api_key)

    def generate_token(self, user_id: str, role: Role = Role.USER, expires_in: int = 3600) -> dict:
        return self.token_auth.generate_token(user_id, role, expires_in)

    def validate_token(self, token: str) -> Optional[dict]:
        return self.token_auth.validate(token)

    def get_status(self) -> dict:
        return {
            "api_keys": self.api_key_auth.get_status(),
            "oauth_providers": list(self.providers.keys()),
        }
