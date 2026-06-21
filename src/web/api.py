"""
Web API + Mobile API — FastAPI-style endpoints, REST/GraphQL,
WebSocket real-time, API gateway with rate limiting.
"""

import time
import random
import hashlib
import string
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class HTTPMethod(Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


@dataclass
class RESTEndpoint:
    path: str = ""
    method: HTTPMethod = HTTPMethod.POST
    description: str = ""
    handler: Optional[Callable] = None
    rate_limit_per_minute: int = 60

    def call(self, params: dict = None) -> dict:
        if self.handler:
            return self.handler(params or {})
        return {"status": "ok", "endpoint": self.path, "method": self.method.value}


@dataclass
class GraphQLEndpoint:
    schema: str = ""
    resolvers: dict = field(default_factory=dict)
    query_count: int = 0

    def resolve(self, query: str, variables: dict = None) -> dict:
        self.query_count += 1
        return {
            "data": {
                "translation": {
                    "source": variables.get("source", "en"),
                    "target": variables.get("target", "hi"),
                    "text": variables.get("text", ""),
                    "result": f"Translated to {variables.get('target', 'hi')}: {variables.get('text', '')}",
                }
            }
        }


@dataclass
class WebSocketHandler:
    endpoint: str = "/ws/translate"
    active_connections: int = 0
    total_messages: int = 0

    def on_message(self, data: dict) -> dict:
        self.total_messages += 1
        return {
            "type": "translation_stream",
            "sequence": self.total_messages,
            "payload": data,
        }


class RateLimiter:
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: dict = {}

    def check(self, client_id: str) -> dict:
        now = time.time()
        if client_id not in self.requests:
            self.requests[client_id] = []
        self.requests[client_id] = [t for t in self.requests[client_id] if now - t < self.window_seconds]
        count = len(self.requests[client_id])
        if count >= self.max_requests:
            return {"allowed": False, "retry_after": self.window_seconds - (now - self.requests[client_id][0])}
        self.requests[client_id].append(now)
        return {"allowed": True, "remaining": self.max_requests - count - 1}


class APIGateway:
    def __init__(self):
        self.endpoints: list[RESTEndpoint] = []
        self.graphql = GraphQLEndpoint()
        self.ws = WebSocketHandler()
        self.rate_limiter = RateLimiter()
        self._register_defaults()

    def _register_defaults(self):
        defaults = [
            ("/api/v1/translate", HTTPMethod.POST, "Translate text", None),
            ("/api/v1/detect", HTTPMethod.POST, "Detect language", None),
            ("/api/v1/stream/start", HTTPMethod.POST, "Start streaming", None),
            ("/api/v1/stream/stop", HTTPMethod.POST, "Stop streaming", None),
            ("/api/v1/voice/clone", HTTPMethod.POST, "Clone voice", None),
            ("/api/v1/user/preferences", HTTPMethod.GET, "Get user preferences", None),
        ]
        for path, method, desc, handler in defaults:
            self.endpoints.append(RESTEndpoint(path=path, method=method, description=desc, handler=handler))

    def handle_request(self, path: str, method: str, client_id: str = "anon", params: dict = None) -> dict:
        rate_check = self.rate_limiter.check(client_id)
        if not rate_check["allowed"]:
            return {"error": "rate_limited", "retry_after": rate_check["retry_after"]}

        for ep in self.endpoints:
            if ep.path == path and ep.method.value == method:
                return ep.call(params)
        return {"error": "not_found", "path": path}

    def get_spec(self) -> dict:
        return {
            "endpoints": [{"path": e.path, "method": e.method.value, "desc": e.description} for e in self.endpoints],
            "graphql": {"schema": self.graphql.schema, "queries": self.graphql.query_count},
            "websocket": {"endpoint": self.ws.endpoint},
        }


SAMPLE_TRANSLATIONS = {
    # English -> other languages
    ("en", "hi"): {"hello world": "नमस्ते दुनिया", "good morning": "शुभ प्रभात", "how are you": "आप कैसे हैं", "thank you": "धन्यवाद", "goodbye": "अलविदा"},
    ("en", "es"): {"hello world": "Hola mundo", "good morning": "Buenos días", "how are you": "¿Cómo estás", "thank you": "Gracias", "goodbye": "Adiós"},
    ("en", "fr"): {"hello world": "Bonjour le monde", "good morning": "Bonjour", "how are you": "Comment allez-vous", "thank you": "Merci", "goodbye": "Au revoir"},
    ("en", "de"): {"hello world": "Hallo Welt", "good morning": "Guten Morgen", "how are you": "Wie geht es Ihnen", "thank you": "Danke", "goodbye": "Auf Wiedersehen"},
    ("en", "te"): {"hello world": "హలో వరల్డ్", "good morning": "శుభోదయం", "how are you": "మీరు ఎలా ఉన్నారు", "thank you": "ధన్యవాదాలు", "goodbye": "వీడ్కోలు"},
    ("en", "ta"): {"hello world": "ஹலோ வேர்ல்ட்", "good morning": "காலை வணக்கம்", "how are you": "நீங்கள் எப்படி இருக்கிறீர்கள்", "thank you": "நன்றி", "goodbye": "பிரியாவிடை"},
    ("en", "kn"): {"hello world": "ಹಲೋ ವರ್ಲ್ಡ್", "good morning": "ಶುಭೋದಯ", "how are you": "ನೀವು ಹೇಗಿದ್ದೀರಿ", "thank you": "ಧನ್ಯವಾದಗಳು", "goodbye": "ವಿದಾಯ"},
    ("en", "bn"): {"hello world": "হ্যালো ওয়ার্ল্ড", "good morning": "সুপ্রভাত", "how are you": "আপনি কেমন আছেন", "thank you": "ধন্যবাদ", "goodbye": "বিদায়"},
    ("en", "ja"): {"hello world": "こんにちは世界", "good morning": "おはようございます", "how are you": "お元気ですか", "thank you": "ありがとう", "goodbye": "さようなら"},
    ("en", "ko"): {"hello world": "안녕하세요 세계", "good morning": "좋은 아침", "how are you": "어떻게 지내세요", "thank you": "감사합니다", "goodbye": "안녕히 계세요"},
    ("en", "zh"): {"hello world": "你好世界", "good morning": "早上好", "how are you": "你好吗", "thank you": "谢谢", "goodbye": "再见"},
    ("en", "ar"): {"hello world": "مرحبا بالعالم", "good morning": "صباح الخير", "how are you": "كيف حالك", "thank you": "شكرا", "goodbye": "وداعا"},
    ("en", "pt"): {"hello world": "Olá mundo", "good morning": "Bom dia", "how are you": "Como você está", "thank you": "Obrigado", "goodbye": "Adeus"},
    ("en", "ru"): {"hello world": "Привет мир", "good morning": "Доброе утро", "how are you": "Как дела", "thank you": "Спасибо", "goodbye": "До свидания"},
    # Reverse: other languages -> English
    ("hi", "en"): {"नमस्ते": "Hello", "शुभ प्रभात": "Good morning", "धन्यवाद": "Thank you", "अलविदा": "Goodbye"},
    ("es", "en"): {"hola": "Hello", "buenos días": "Good morning", "gracias": "Thank you", "adiós": "Goodbye"},
    ("fr", "en"): {"bonjour": "Hello", "merci": "Thank you", "au revoir": "Goodbye"},
}


class WebAPI:
    def __init__(self):
        self.gateway = APIGateway()
        self.host = "0.0.0.0"
        self.port = 8080
        self.docs_url = "/docs"

    def translate_rest(self, text: str, source: str = "en", target: str = "hi", client_id: str = "web_user") -> dict:
        # Check rate limit first
        rate_check = self.gateway.rate_limiter.check(client_id)
        if not rate_check["allowed"]:
            return {"error": "rate_limited", "retry_after": rate_check["retry_after"]}

        text_lower = text.strip().lower()
        # Strip ASCII punctuation only (preserves Unicode chars like Hindi marks)
        text_clean = text_lower.translate(str.maketrans('', '', string.punctuation))
        confidence = 0.95
        translated = None

        # Lookup in sample translations
        lookup = SAMPLE_TRANSLATIONS.get((source, target))
        if lookup:
            translated = lookup.get(text_clean)
            if not translated:
                translated = lookup.get(text_lower)
            if not translated:
                # Try partial match (first few words)
                for phrase, translation in lookup.items():
                    if text_clean.startswith(phrase):
                        suffix = text[len(phrase):]
                        translated = translation + suffix
                        confidence = 0.85
                        break

        # Fallback simulated translation
        if not translated:
            alt_map = {
                "hi": "अनुवाद", "te": "అనువాదం", "ta": "மொழிபெயர்ப்பு",
                "es": "Traducción", "fr": "Traduction", "de": "Übersetzung",
                "ja": "翻訳", "ko": "번역", "zh": "翻译", "ar": "ترجمة",
            }
            prefix = alt_map.get(target, f"[{target}]")
            translated = f"{prefix}: {text}"
            confidence = 0.70

        return {
            "text": text,
            "translated": translated,
            "source": source,
            "target": target,
            "confidence": confidence,
            "timestamp": time.time(),
        }

    def stream_start(self, url: str, target_lang: str, client_id: str = "web_user") -> dict:
        return self.gateway.handle_request(
            "/api/v1/stream/start", "POST", client_id,
            {"url": url, "target": target_lang},
        )

    def get_status(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "docs": self.docs_url,
            "endpoints": len(self.gateway.endpoints),
            "rate_limit": {"max": self.gateway.rate_limiter.max_requests, "window_s": self.gateway.rate_limiter.window_seconds},
        }


class MobileAPI:
    def __init__(self):
        self.web = WebAPI()
        self.push_tokens: dict = {}
        self.devices: dict = {}

    def register_device(self, device_id: str, platform: str = "android", push_token: str = "") -> dict:
        self.devices[device_id] = {"platform": platform, "registered_at": time.time()}
        if push_token:
            self.push_tokens[device_id] = push_token
        return {"registered": True, "device_id": device_id}

    def translate_mobile(self, text: str, source: str = "en", target: str = "hi", device_id: str = "mobile_1") -> dict:
        return self.web.translate_rest(text, source, target, device_id)

    def get_devices(self) -> dict:
        return {"devices": self.devices, "push_tokens": len(self.push_tokens)}
