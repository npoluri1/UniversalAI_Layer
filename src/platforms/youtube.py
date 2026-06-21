import logging
from ..models.schemas import PlatformType, MediaChunk
from .base import BasePlatform

logger = logging.getLogger(__name__)


class YouTubePlatform(BasePlatform):
    def __init__(self):
        super().__init__(PlatformType.YOUTUBE)

    def fetch_media(self, url: str, **kwargs) -> list[MediaChunk]:
        logger.info(f"Fetching YouTube media from: {url}")
        chunk = MediaChunk(
            text="Simulated YouTube video transcript for AI technology overview.",
            language="en",
            start_time=0.0,
            end_time=120.0,
            sequence=0,
            metadata={
                "url": url,
                "title": "AI Technology Overview",
                "duration": 120,
                "resolution": "1920x1080",
                "fps": 30,
                "has_captions": True,
                "format": "mp4",
            },
        )
        return [chunk]

    def get_metadata(self, url: str) -> dict:
        return {
            "title": "AI Technology Overview",
            "duration_seconds": 120,
            "author": "TechChannel",
            "language": "en",
            "has_captions": True,
            "resolution": "1080p",
        }
