"""
MCP Protocol — Message types, error codes, and response formats
for the Model Context Protocol implementation.
"""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class MCPRole(Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class MCPErrorCode(Enum):
    SUCCESS = 0
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    TOOL_EXECUTION_ERROR = -32000
    RESOURCE_NOT_FOUND = -32001
    AUTHENTICATION_ERROR = -32002
    RATE_LIMITED = -32003
    TIMEOUT = -32004


@dataclass
class MCPMessage:
    """A message in the MCP protocol."""
    role: MCPRole = MCPRole.USER
    content: str = ""
    tool_calls: list = field(default_factory=list)
    name: str = ""
    metadata: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "role": self.role.value,
            "content": self.content,
            "tool_calls": self.tool_calls,
            "name": self.name,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }


@dataclass
class MCPResponse:
    """A response in the MCP protocol."""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    success: bool = True
    error_code: MCPErrorCode = MCPErrorCode.SUCCESS
    error_message: str = ""
    data: Any = None
    messages: list = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "message_id": self.message_id,
            "success": self.success,
            "error": {
                "code": self.error_code.value,
                "message": self.error_message,
            } if not self.success else None,
            "data": self.data,
            "messages": [m.to_dict() if isinstance(m, MCPMessage) else m for m in self.messages],
            "timestamp": self.timestamp,
        }

    @classmethod
    def error(cls, code: MCPErrorCode, message: str) -> "MCPResponse":
        return cls(success=False, error_code=code, error_message=message)

    @classmethod
    def ok(cls, data: Any = None) -> "MCPResponse":
        return cls(success=True, data=data)


@dataclass
class MCPRequest:
    """An incoming MCP request."""
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    method: str = ""
    params: dict = field(default_factory=dict)
    context: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "request_id": self.request_id,
            "method": self.method,
            "params": self.params,
            "context": self.context,
            "timestamp": self.timestamp,
        }
