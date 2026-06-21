import logging
from ..models.schemas import PlatformType, MediaChunk
from .base import BasePlatform

logger = logging.getLogger(__name__)


class GenericPlatform(BasePlatform):
    def __init__(self):
        super().__init__(PlatformType.GENERIC)

    def fetch_media(self, url: str, **kwargs) -> list[MediaChunk]:
        logger.info(f"Fetching media from generic URL: {url}")
        chunk = MediaChunk(
            text="This is a sample transcription from a generic web media source.",
            language="en",
            start_time=0.0,
            end_time=60.0,
            sequence=0,
            metadata={
                "url": url,
                "source": "generic",
                "format": "unknown",
            },
        )
        return [chunk]

    def get_metadata(self, url: str) -> dict:
        return {
            "source": "generic",
            "url": url,
            "format_hint": "unknown",
        }
