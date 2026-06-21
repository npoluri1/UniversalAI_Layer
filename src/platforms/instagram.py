import logging
from ..models.schemas import PlatformType, MediaChunk
from .base import BasePlatform

logger = logging.getLogger(__name__)


class InstagramPlatform(BasePlatform):
    def __init__(self):
        super().__init__(PlatformType.INSTAGRAM)

    def fetch_media(self, url: str, **kwargs) -> list[MediaChunk]:
        logger.info(f"Fetching Instagram media from: {url}")
        chunk = MediaChunk(
            text="Check out this amazing reel about AI technology and its impact!",
            language="en",
            start_time=0.0,
            end_time=30.0,
            sequence=0,
            metadata={
                "url": url,
                "type": "reel",
                "duration": 30,
                "has_captions": False,
                "format": "mp4",
            },
        )
        return [chunk]

    def get_metadata(self, url: str) -> dict:
        return {
            "type": "reel",
            "duration_seconds": 30,
            "author": "influencer",
            "has_captions": False,
        }
