import time
import logging
from abc import ABC, abstractmethod
from typing import Optional

from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext

logger = logging.getLogger(__name__)


class AgentState:
    def __init__(self, config: AgentConfig):
        self.config = config
        self.status = AgentStatus.IDLE
        self.last_message: Optional[AgentMessage] = None
        self.start_time: float = 0.0
        self.total_processed: int = 0
        self.errors: list = []

    def reset(self):
        self.status = AgentStatus.IDLE
        self.last_message = None
        self.errors.clear()


class BaseAgent(ABC):
    def __init__(self, config: AgentConfig):
        self.config = config
        self.state = AgentState(config)
        logger.info(f"Agent [{config.agent_id}] initialized with role {config.role.value}")

    @abstractmethod
    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        ...

    def can_handle(self, message: AgentMessage) -> bool:
        return True

    def before_process(self, message: AgentMessage):
        self.state.status = AgentStatus.PROCESSING
        self.state.start_time = time.time()
        logger.info(f"[{self.config.agent_id}] processing message {message.message_id[:8]}...")

    def after_process(self, result: AgentMessage):
        self.state.last_message = result
        self.state.total_processed += 1
        elapsed = time.time() - self.state.start_time
        if result.status == AgentStatus.FAILED:
            self.state.errors.append(result.error)
            logger.error(f"[{self.config.agent_id}] failed in {elapsed:.2f}s: {result.error}")
        else:
            logger.info(f"[{self.config.agent_id}] completed in {elapsed:.2f}s")
        self.state.status = result.status

    def build_response(self, role: AgentRole, payload: dict, status=AgentStatus.COMPLETED, error=None) -> AgentMessage:
        return AgentMessage(
            agent_id=self.config.agent_id,
            role=role,
            status=status,
            payload=payload,
            error=error,
        )

    def get_metrics(self) -> dict:
        return {
            "agent_id": self.config.agent_id,
            "role": self.config.role.value,
            "status": self.state.status.value,
            "total_processed": self.state.total_processed,
            "error_count": len(self.state.errors),
            "uptime": time.time() - self.state.start_time if self.state.start_time else 0,
        }
