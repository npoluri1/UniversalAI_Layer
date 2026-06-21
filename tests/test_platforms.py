import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.platforms import YouTubePlatform, InstagramPlatform, FacebookPlatform, PodcastPlatform, GenericPlatform
from src.models.schemas import PlatformType


def _test_platform(platform, expected_type, url):
    assert platform.platform_type == expected_type
    assert platform.connect() is True

    chunks = platform.fetch_media(url)
    assert len(chunks) > 0
    for chunk in chunks:
        assert chunk.text is not None
        assert chunk.sequence >= 0

    meta = platform.get_metadata(url)
    assert isinstance(meta, dict)

    msg = platform.to_agent_message(chunks, extra_key="test_extra")
    assert msg.payload["platform"] == expected_type.value
    assert msg.payload["chunk_count"] == len(chunks)

    platform.disconnect()
    assert platform.connected is False


def test_youtube():
    _test_platform(YouTubePlatform(), PlatformType.YOUTUBE, "https://youtube.com/watch?v=test")


def test_instagram():
    _test_platform(InstagramPlatform(), PlatformType.INSTAGRAM, "https://instagram.com/reel/test")


def test_facebook():
    _test_platform(FacebookPlatform(), PlatformType.FACEBOOK, "https://facebook.com/watch/test")


def test_podcast():
    _test_platform(PodcastPlatform(), PlatformType.PODCAST, "https://podcast.example.com/ep1")


def test_generic():
    _test_platform(GenericPlatform(), PlatformType.GENERIC, "https://example.com/media")
