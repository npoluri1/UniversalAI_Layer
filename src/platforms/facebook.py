import logging
from ..models.schemas import PlatformType, MediaChunk
from .base import BasePlatform

logger = logging.getLogger(__name__)


class FacebookPlatform(BasePlatform):
    def __init__(self):
        super().__init__(PlatformType.FACEBOOK)

    def fetch_media(self, url: str, **kwargs) -> list[MediaChunk]:
        logger.info(f"Fetching Facebook video from: {url}")
        chunk = MediaChunk(
            text="Facebook live session discussing the future of AI and machine learning.",
            language="en",
            start_time=0.0,
            end_time=180.0,
            sequence=0,
            metadata={
                "url": url,
                "type": "video",
                "duration": 180,
                "is_live": False,
                "format": "mp4",
            },
        )
        return [chunk]

    def get_metadata(self, url: str) -> dict:
        return {
            "type": "video",
            "duration_seconds": 180,
            "author": "page_owner",
            "is_live": False,
        }
