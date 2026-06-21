import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Settings:
    app_name: str = "UniversalAI_Layer"
    version: str = "0.1.0"
    debug: bool = True
    log_level: str = "INFO"

    model_cache_dir: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "data", "models"
    )
    output_dir: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "data", "output"
    )
    cache_dir: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "data", "cache"
    )

    supported_languages: list = field(default_factory=lambda: [
        "en", "hi", "te", "ta", "kn", "ml", "mr", "gu", "bn", "pa",
        "es", "fr", "de", "it", "pt", "ru", "ja", "ko", "zh", "ar",
        "tr", "nl", "pl", "vi", "th"
    ])

    max_audio_chunk_seconds: float = 10.0
    target_latency_ms: int = 1000

    whisper_model_size: str = "base"
    tts_engine: str = "simulated"

    streaming_buffer_size: int = 4096
    websocket_port: int = 8765

    robotics_enabled: bool = True
    robotics_edge_device: str = "simulated"


SETTINGS = Settings()
