import logging
from ..models.schemas import PlatformType, MediaChunk
from .base import BasePlatform

logger = logging.getLogger(__name__)


class PodcastPlatform(BasePlatform):
    def __init__(self):
        super().__init__(PlatformType.PODCAST)
        self.supported_feeds = ["rss", "atom", "json"]

    def fetch_media(self, url: str, **kwargs) -> list[MediaChunk]:
        logger.info(f"Fetching podcast from: {url}")
        chunks = []
        segments = [
            ("Welcome to the AI podcast. Today we discuss large language models.", 0, 30),
            ("GPT models have transformed how we interact with AI systems.", 30, 90),
            ("The future of multi-agent systems looks very promising.", 90, 150),
            ("Thank you for listening. Subscribe for more episodes.", 150, 180),
        ]
        for i, (text, start, end) in enumerate(segments):
            chunks.append(MediaChunk(
                text=text,
                language="en",
                audio_bytes=f"audio_segment_{i}".encode(),
                start_time=float(start),
                end_time=float(end),
                sequence=i,
                metadata={"segment": i, "format": "mp3"},
            ))
        return chunks

    def get_metadata(self, url: str) -> dict:
        return {
            "title": "AI Podcast Episode",
            "duration_seconds": 180,
            "host": "AI Host",
            "episode": 42,
            "format": "mp3",
            "bitrate": 128,
        }
