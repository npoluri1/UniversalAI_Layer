import time
import uuid
import json
import hashlib
import hmac
import logging
from dataclasses import dataclass, field
from typing import Any, Optional, Callable

logger = logging.getLogger(__name__)


@dataclass
class APIEndpoint:
    path: str = ""
    method: str = "GET"
    version: str = "v1"
    handler: Optional[Callable] = None
    rate_limit: int = 60
    auth_required: bool = True
    description: str = ""

    def match(self, request_path: str, request_method: str) -> bool:
        return self.path == request_path and self.method.upper() == request_method.upper()


class APIVersionRouter:
    def __init__(self):
        self.versions: dict[str, dict[str, APIEndpoint]] = {}
        self.default_version = "v1"

    def register(self, version: str, endpoint: APIEndpoint):
        self.versions.setdefault(version, {})[f"{endpoint.method}:{endpoint.path}"] = endpoint

    def resolve(self, path: str, method: str, version: str = "") -> Optional[APIEndpoint]:
        v = version or self.default_version
        for ver in [v, self.default_version]:
            endpoint = self.versions.get(ver, {}).get(f"{method}:{path}")
            if endpoint:
                return endpoint
        return None

    def list_endpoints(self, version: str = "") -> list[dict]:
        v = version or self.default_version
        return [{"path": ep.path, "method": ep.method, "description": ep.description, "auth_required": ep.auth_required}
                for ep in self.versions.get(v, {}).values()]


@dataclass
class WebhookRegistration:
    webhook_id: str = field(default_factory=lambda: f"wh-{uuid.uuid4().hex[:12]}")
    url: str = ""
    events: list = field(default_factory=list)
    secret: str = field(default_factory=lambda: uuid.uuid4().hex)
    retry_count: int = 3
    timeout_seconds: int = 10
    created_at: float = field(default_factory=time.time)
    last_triggered: Optional[float] = None
    success_count: int = 0
    failure_count: int = 0
    active: bool = True

    def sign_payload(self, payload: str) -> str:
        return hmac.new(self.secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


class WebhookManager:
    def __init__(self):
        self.webhooks: dict[str, WebhookRegistration] = {}
        self.deliveries: list = []

    def register(self, url: str, events: list[str], secret: str = "") -> WebhookRegistration:
        wh = WebhookRegistration(url=url, events=events, secret=secret or uuid.uuid4().hex)
        self.webhooks[wh.webhook_id] = wh
        logger.info(f"Webhook registered: {url} for events {events}")
        return wh

    def unregister(self, webhook_id: str):
        self.webhooks.pop(webhook_id, None)

    def dispatch(self, event: str, payload: dict) -> list:
        results = []
        for wh in self.webhooks.values():
            if event in wh.events:
                delivery = {
                    "webhook_id": wh.webhook_id,
                    "url": wh.url,
                    "event": event,
                    "payload": payload,
                    "timestamp": time.time(),
                    "success": True,
                }
                self.deliveries.append(delivery)
                wh.last_triggered = time.time()
                wh.success_count += 1
                results.append(delivery)
        return results

    def get_status(self) -> dict:
        return {
            "registered": len(self.webhooks),
            "deliveries": len(self.deliveries),
            "successful": sum(1 for d in self.deliveries if d["success"]),
        }


class PluginRegistry:
    def __init__(self):
        self.plugins: dict[str, dict] = {}

    def register(self, name: str, plugin: Any, version: str = "1.0.0", description: str = ""):
        self.plugins[name] = {"plugin": plugin, "version": version, "description": description, "registered_at": time.time()}

    def unregister(self, name: str):
        self.plugins.pop(name, None)

    def get(self, name: str) -> Optional[Any]:
        entry = self.plugins.get(name)
        return entry["plugin"] if entry else None

    def list(self) -> list[dict]:
        return [{"name": name, "version": info["version"], "description": info["description"]} for name, info in self.plugins.items()]


class APIGateway:
    def __init__(self):
        self.router = APIVersionRouter()
        self.webhooks = WebhookManager()
        self.plugins = PluginRegistry()
        self.stats: dict = {"requests": 0, "errors": 0, "total_latency_ms": 0.0}

    def handle_request(self, path: str, method: str, version: str = "", body: dict = None) -> dict:
        start = time.time()
        self.stats["requests"] += 1
        endpoint = self.router.resolve(path, method, version)
        if not endpoint:
            self.stats["errors"] += 1
            return {"error": "not_found", "status": 404}
        try:
            result = endpoint.handler(body or {}) if endpoint.handler else {"message": "no_handler"}
            latency = (time.time() - start) * 1000
            self.stats["total_latency_ms"] += latency
            return {"data": result, "status": 200, "latency_ms": round(latency, 2)}
        except Exception as e:
            self.stats["errors"] += 1
            return {"error": str(e), "status": 500}

    def get_status(self) -> dict:
        avg_latency = self.stats["total_latency_ms"] / max(self.stats["requests"], 1)
        return {
            "requests": self.stats["requests"],
            "errors": self.stats["errors"],
            "avg_latency_ms": round(avg_latency, 2),
            "versions": list(self.router.versions.keys()),
            "endpoints": len(self.router.list_endpoints()),
            "webhooks": self.webhooks.get_status(),
            "plugins": self.plugins.list(),
        }
