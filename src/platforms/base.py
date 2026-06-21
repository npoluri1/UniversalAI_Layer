import time
import logging
from abc import ABC, abstractmethod
from typing import Optional

from ..models.schemas import AgentMessage, AgentRole, AgentStatus, PlatformType, MediaChunk

logger = logging.getLogger(__name__)


class BasePlatform(ABC):
    def __init__(self, platform_type: PlatformType):
        self.platform_type = platform_type
        self.connected = False
        self.session_start = 0.0

    @abstractmethod
    def fetch_media(self, url: str, **kwargs) -> list[MediaChunk]:
        ...

    @abstractmethod
    def get_metadata(self, url: str) -> dict:
        ...

    def connect(self) -> bool:
        self.connected = True
        self.session_start = time.time()
        logger.info(f"Connected to {self.platform_type.value}")
        return True

    def disconnect(self):
        self.connected = False
        logger.info(f"Disconnected from {self.platform_type.value}")

    def to_agent_message(self, chunks: list[MediaChunk], **extra) -> AgentMessage:
        return AgentMessage(
            agent_id=f"platform-{self.platform_type.value}",
            role=AgentRole.SPEECH,
            status=AgentStatus.COMPLETED,
            payload={
                "chunks": chunks,
                "platform": self.platform_type.value,
                "chunk_count": len(chunks),
                **extra,
            },
        )
