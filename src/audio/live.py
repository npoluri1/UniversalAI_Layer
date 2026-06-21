import time
import random
import threading
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class AudioSource(Enum):
    MICROPHONE = "microphone"
    FILE = "file"
    STREAM = "stream"
    SIMULATED = "simulated"


@dataclass
class AudioChunk:
    data: bytes = b""
    sample_rate: int = 16000
    channels: int = 1
    sample_width: int = 2
    sequence: int = 0
    timestamp: float = field(default_factory=time.time)
    duration_s: float = 0.1


class LiveAudioStream:
    def __init__(self, source: AudioSource = AudioSource.SIMULATED, sample_rate: int = 16000):
        self.source = source
        self.sample_rate = sample_rate
        self.is_streaming = False
        self._thread: Optional[threading.Thread] = None
        self._callbacks: list = []
        self.chunks_captured = 0

    def register_callback(self, callback):
        self._callbacks.append(callback)

    def start(self) -> dict:
        if self.is_streaming:
            return {"status": "already_streaming"}
        self.is_streaming = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        logger.info(f"Live audio stream started (source: {self.source.value}, {self.sample_rate}Hz)")
        return {
            "status": "streaming",
            "source": self.source.value,
            "sample_rate": self.sample_rate,
        }

    def stop(self) -> dict:
        self.is_streaming = False
        if self._thread:
            self._thread.join(timeout=2)
        logger.info(f"Live audio stream stopped ({self.chunks_captured} chunks captured)")
        return {"status": "stopped", "chunks_captured": self.chunks_captured}

    def _capture_loop(self):
        while self.is_streaming:
            chunk = self._capture_chunk()
            for cb in self._callbacks:
                try:
                    cb(chunk)
                except Exception as e:
                    logger.error(f"Audio callback error: {e}")
            time.sleep(chunk.duration_s * 0.8)

    def _capture_chunk(self) -> AudioChunk:
        if self.source == AudioSource.SIMULATED:
            data = bytes([random.randint(0, 255) for _ in range(self.sample_rate * 2 // 10)])
        else:
            data = b"\x00" * (self.sample_rate * 2 // 10)
        chunk = AudioChunk(
            data=data,
            sample_rate=self.sample_rate,
            sequence=self.chunks_captured,
            duration_s=0.1,
        )
        self.chunks_captured += 1
        return chunk

    def get_status(self) -> dict:
        return {
            "streaming": self.is_streaming,
            "source": self.source.value,
            "sample_rate": self.sample_rate,
            "chunks_captured": self.chunks_captured,
        }


class AudioProcessor:
    def __init__(self):
        self.stream = LiveAudioStream()

    def process_chunk(self, chunk: AudioChunk, target_language: str) -> dict:
        return {
            "sequence": chunk.sequence,
            "duration_s": chunk.duration_s,
            "sample_rate": chunk.sample_rate,
            "target_language": target_language,
            "processed": True,
        }

    def start_live_translation(self, target_language: str) -> dict:
        result = self.stream.start()
        if result["status"] == "streaming":
            self.stream.register_callback(lambda c: self.process_chunk(c, target_language))
        return result

    def stop_live_translation(self) -> dict:
        return self.stream.stop()

    def get_status(self) -> dict:
        return {
            "stream": self.stream.get_status(),
        }
