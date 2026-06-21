"""
MCP (Model Context Protocol) Server — AI model interoperability protocol,
tool registry, server endpoints, and client interfaces for the Universal AI Layer.
"""

from .server import MCPServer, MCPTool, MCPResource, MCPPrompt, ToolRegistry
from .protocol import MCPMessage, MCPResponse, MCPRequest, MCPErrorCode, MCPRole
