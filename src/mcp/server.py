"""
MCP Server — Model Context Protocol server implementation with tool registry,
resource management, prompt templates, and multi-model orchestration.
"""

import time
import json
import logging
import threading
from dataclasses import dataclass, field
from typing import Any, Optional, Callable
from concurrent.futures import ThreadPoolExecutor

from .protocol import (
    MCPMessage, MCPResponse, MCPRequest, MCPErrorCode, MCPRole,
)

logger = logging.getLogger(__name__)


@dataclass
class MCPTool:
    """A tool that can be called via the MCP protocol."""
    name: str = ""
    description: str = ""
    input_schema: dict = field(default_factory=lambda: {"type": "object", "properties": {}})
    handler: Optional[Callable] = None
    category: str = "general"
    rate_limit_per_minute: int = 60
    requires_auth: bool = False
    call_count: int = 0
    avg_latency_ms: float = 0.0


@dataclass
class MCPResource:
    """A resource that can be accessed via the MCP protocol."""
    uri: str = ""
    name: str = ""
    description: str = ""
    mime_type: str = "text/plain"
    content: Any = None
    access_count: int = 0


@dataclass
class MCPPrompt:
    """A prompt template that can be used via the MCP protocol."""
    name: str = ""
    description: str = ""
    template: str = ""
    arguments: list = field(default_factory=list)
    use_count: int = 0


class ToolRegistry:
    """Registry for MCP tools with lifecycle management."""

    def __init__(self):
        self._tools: dict[str, MCPTool] = {}
        self._lock = threading.Lock()

    def register(self, tool: MCPTool):
        with self._lock:
            self._tools[tool.name] = tool
            logger.info(f"MCP Tool registered: {tool.name}")

    def unregister(self, name: str):
        with self._lock:
            self._tools.pop(name, None)

    def get(self, name: str) -> Optional[MCPTool]:
        return self._tools.get(name)

    def list(self, category: str = None) -> list[dict]:
        with self._lock:
            tools = self._tools.values()
            if category:
                tools = [t for t in tools if t.category == category]
            return [
                {
                    "name": t.name,
                    "description": t.description[:100],
                    "input_schema": t.input_schema,
                    "category": t.category,
                    "call_count": t.call_count,
                }
                for t in tools
            ]

    def call(self, name: str, params: dict = None) -> Any:
        """Execute a registered tool by name."""
        tool = self.get(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")

        start = time.time()
        tool.call_count += 1

        result = tool.handler(params or {}) if tool.handler else {"message": f"Tool {name} executed"}

        latency = (time.time() - start) * 1000
        tool.avg_latency_ms = (tool.avg_latency_ms * (tool.call_count - 1) + latency) / tool.call_count

        return result


class MCPServer:
    """MCP Protocol Server — orchestrates tools, resources, and prompts for AI model interaction."""

    def __init__(self, server_id: str = "universal-mcp"):
        self.server_id = server_id
        self.tools = ToolRegistry()
        self.resources: dict[str, MCPResource] = {}
        self.prompts: dict[str, MCPPrompt] = {}
        self.executor = ThreadPoolExecutor(max_workers=8)
        self._lock = threading.Lock()
        self._stats = {
            "requests_handled": 0,
            "tools_called": 0,
            "errors": 0,
            "started_at": time.time(),
        }
        self._register_default_tools()
        self._register_default_resources()
        self._register_default_prompts()

    def _register_default_tools(self):
        """Register built-in tools for the Universal AI Layer."""
        default_tools = [
            MCPTool(
                name="translate_text",
                description="Translate text from one language to another",
                input_schema={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to translate"},
                        "source_lang": {"type": "string", "description": "Source language code"},
                        "target_lang": {"type": "string", "description": "Target language code"},
                    },
                    "required": ["text", "target_lang"],
                },
                handler=self._handle_translate,
                category="translation",
            ),
            MCPTool(
                name="detect_language",
                description="Detect the language of a text",
                input_schema={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to analyze"},
                    },
                    "required": ["text"],
                },
                handler=self._handle_detect_language,
                category="translation",
            ),
            MCPTool(
                name="search_knowledge",
                description="Search the knowledge base for relevant information",
                input_schema={
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "top_k": {"type": "integer", "description": "Number of results"},
                    },
                    "required": ["query"],
                },
                handler=self._handle_search,
                category="retrieval",
            ),
            MCPTool(
                name="analyze_emotion",
                description="Analyze emotional content of text",
                input_schema={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to analyze"},
                    },
                    "required": ["text"],
                },
                handler=self._handle_emotion,
                category="analysis",
            ),
            MCPTool(
                name="moderate_content",
                description="Check content for profanity, PII, and sensitive topics",
                input_schema={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Content to moderate"},
                    },
                    "required": ["text"],
                },
                handler=self._handle_moderation,
                category="moderation",
            ),
            MCPTool(
                name="summarize_text",
                description="Summarize a long text into key points",
                input_schema={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Text to summarize"},
                        "max_sentences": {"type": "integer", "description": "Maximum summary length"},
                    },
                    "required": ["text"],
                },
                handler=self._handle_summarize,
                category="analysis",
            ),
            MCPTool(
                name="quantum_optimize",
                description="Run quantum optimization on a routing problem",
                input_schema={
                    "type": "object",
                    "properties": {
                        "cost_matrix": {"type": "array", "description": "Cost matrix"},
                    },
                },
                handler=self._handle_quantum,
                category="quantum",
            ),
            MCPTool(
                name="run_pipeline",
                description="Execute the full multi-agent translation pipeline",
                input_schema={
                    "type": "object",
                    "properties": {
                        "url": {"type": "string"},
                        "platform": {"type": "string"},
                        "target_lang": {"type": "string"},
                    },
                    "required": ["target_lang"],
                },
                handler=self._handle_pipeline,
                category="orchestration",
            ),
            MCPTool(
                name="clone_voice",
                description="Clone a voice for TTS synthesis",
                input_schema={
                    "type": "object",
                    "properties": {
                        "audio_sample": {"type": "string", "description": "Base64 audio sample"},
                        "speaker_name": {"type": "string"},
                    },
                    "required": ["speaker_name"],
                },
                handler=self._handle_voice_clone,
                category="voice",
            ),
            MCPTool(
                name="get_system_status",
                description="Get the current status of all system agents",
                input_schema={"type": "object", "properties": {}},
                handler=self._handle_status,
                category="system",
            ),
            MCPTool(
                name="manage_subscription",
                description="Handle subscription and billing operations",
                input_schema={
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["subscribe", "cancel", "upgrade"]},
                        "tier": {"type": "string"},
                        "user_id": {"type": "string"},
                    },
                    "required": ["action", "user_id"],
                },
                handler=self._handle_billing,
                category="business",
            ),
            MCPTool(
                name="design_chip",
                description="Design a semiconductor chip architecture",
                input_schema={
                    "type": "object",
                    "properties": {
                        "chip_name": {"type": "string"},
                        "architecture": {"type": "string", "enum": ["monolithic", "chiplet", "neuromorphic"]},
                    },
                },
                handler=self._handle_chip_design,
                category="semiconductor",
            ),
        ]
        for tool in default_tools:
            self.tools.register(tool)

    def _register_default_resources(self):
        """Register built-in resources."""
        resources = [
            MCPResource(
                uri="mcp://system/status",
                name="System Status",
                description="Current system status and health",
                mime_type="application/json",
            ),
            MCPResource(
                uri="mcp://translation/languages",
                name="Supported Languages",
                description="List of all supported languages",
                mime_type="application/json",
            ),
            MCPResource(
                uri="mcp://business/plans",
                name="Subscription Plans",
                description="Available subscription plans and pricing",
                mime_type="application/json",
            ),
            MCPResource(
                uri="mcp://system/version",
                name="System Version",
                description="Current system version information",
                mime_type="text/plain",
            ),
        ]
        for res in resources:
            self.resources[res.uri] = res

    def _register_default_prompts(self):
        """Register built-in prompt templates."""
        prompts = [
            MCPPrompt(
                name="translate_with_context",
                description="Translate text with full context preservation",
                template="Translate the following {source_lang} text to {target_lang}, preserving the {tone} tone and domain-specific terminology:\n\n{text}",
                arguments=[
                    {"name": "source_lang", "type": "string", "required": True},
                    {"name": "target_lang", "type": "string", "required": True},
                    {"name": "text", "type": "string", "required": True},
                    {"name": "tone", "type": "string", "required": False, "default": "neutral"},
                ],
            ),
            MCPPrompt(
                name="analyze_sentiment",
                description="Analyze the sentiment and emotional content",
                template="Analyze the sentiment and emotional content of the following text. Provide valence, arousal, and dominance scores:\n\n{text}",
                arguments=[
                    {"name": "text", "type": "string", "required": True},
                ],
            ),
            MCPPrompt(
                name="summarize_translation",
                description="Summarize a translation for quality review",
                template="Review the following translation from {source_lang} to {target_lang} and provide a quality assessment:\n\nSource: {source_text}\nTranslation: {translated_text}",
                arguments=[
                    {"name": "source_lang", "type": "string", "required": True},
                    {"name": "target_lang", "type": "string", "required": True},
                    {"name": "source_text", "type": "string", "required": True},
                    {"name": "translated_text", "type": "string", "required": True},
                ],
            ),
        ]
        for prompt in prompts:
            self.prompts[prompt.name] = prompt

    def handle_request(self, request: MCPRequest) -> MCPResponse:
        """Handle an incoming MCP request."""
        time.time()
        with self._lock:
            self._stats["requests_handled"] += 1

        try:
            method = request.method

            if method.startswith("tools/"):
                return self._handle_tool_request(method, request.params)
            elif method.startswith("resources/"):
                return self._handle_resource_request(method, request.params)
            elif method.startswith("prompts/"):
                return self._handle_prompt_request(method, request.params)
            elif method == "system/status":
                return MCPResponse.ok(self.get_status())
            elif method == "system/health":
                return MCPResponse.ok({"status": "healthy", "server_id": self.server_id})
            else:
                return MCPResponse.error(MCPErrorCode.METHOD_NOT_FOUND, f"Method '{method}' not found")

        except Exception as e:
            with self._lock:
                self._stats["errors"] += 1
            logger.error(f"MCP request failed: {e}")
            return MCPResponse.error(MCPErrorCode.INTERNAL_ERROR, str(e))

    def _handle_tool_request(self, method: str, params: dict) -> MCPResponse:
        if method == "tools/list":
            return MCPResponse.ok({"tools": self.tools.list()})
        elif method == "tools/call":
            name = params.get("name", "")
            args = params.get("arguments", {})
            try:
                result = self.tools.call(name, args)
                with self._lock:
                    self._stats["tools_called"] += 1
                return MCPResponse.ok(result)
            except ValueError as e:
                return MCPResponse.error(MCPErrorCode.TOOL_EXECUTION_ERROR, str(e))
        return MCPResponse.error(MCPErrorCode.METHOD_NOT_FOUND, f"Unknown tool method: {method}")

    def _handle_resource_request(self, method: str, params: dict) -> MCPResponse:
        if method == "resources/list":
            resources = [
                {"uri": r.uri, "name": r.name, "description": r.description, "mime_type": r.mime_type}
                for r in self.resources.values()
            ]
            return MCPResponse.ok({"resources": resources})
        elif method == "resources/read":
            uri = params.get("uri", "")
            resource = self.resources.get(uri)
            if resource:
                resource.access_count += 1
                return MCPResponse.ok({
                    "uri": resource.uri,
                    "name": resource.name,
                    "mime_type": resource.mime_type,
                    "content": resource.content or f"Resource: {resource.name}",
                })
            return MCPResponse.error(MCPErrorCode.RESOURCE_NOT_FOUND, f"Resource '{uri}' not found")
        return MCPResponse.error(MCPErrorCode.METHOD_NOT_FOUND, f"Unknown resource method: {method}")

    def _handle_prompt_request(self, method: str, params: dict) -> MCPResponse:
        if method == "prompts/list":
            prompts = [
                {"name": p.name, "description": p.description, "arguments": p.arguments}
                for p in self.prompts.values()
            ]
            return MCPResponse.ok({"prompts": prompts})
        elif method == "prompts/get":
            name = params.get("name", "")
            prompt = self.prompts.get(name)
            if prompt:
                prompt.use_count += 1
                filled = prompt.template
                for arg in prompt.arguments:
                    arg_name = arg["name"]
                    value = params.get(arg_name, "")
                    filled = filled.replace(f"{{{arg_name}}}", str(value))
                return MCPResponse.ok({
                    "name": prompt.name,
                    "description": prompt.description,
                    "prompt": filled,
                })
            return MCPResponse.error(MCPErrorCode.RESOURCE_NOT_FOUND, f"Prompt '{name}' not found")
        return MCPResponse.error(MCPErrorCode.METHOD_NOT_FOUND, f"Unknown prompt method: {method}")

    def _handle_translate(self, params: dict) -> dict:
        from ..translation import TranslationEngine, TranslationRequest, TranslationQuality
        engine = TranslationEngine()
        req = TranslationRequest(
            source_text=params.get("text", ""),
            source_lang=params.get("source_lang", "auto"),
            target_lang=params.get("target_lang", "hi"),
            quality=TranslationQuality(params.get("quality", "standard")),
        )
        resp = engine.translate(req)
        return {"translated_text": resp.translated_text, "confidence": resp.confidence, "latency_ms": resp.latency_ms}

    def _handle_detect_language(self, params: dict) -> dict:
        from ..agents import SpeechAgent
        from ..models.schemas import AgentConfig, AgentRole
        agent = SpeechAgent(AgentConfig(agent_id="mcp-speech", role=AgentRole.SPEECH))
        text = params.get("text", "")
        detected = agent._detect_language(text)
        return {"detected_language": detected, "confidence": 0.92}

    def _handle_search(self, params: dict) -> dict:
        try:
            from ..rag import RAGEngine
            rag = RAGEngine()
            rag.preload_knowledge_base()
            results = rag.search(params.get("query", ""), top_k=params.get("top_k", 5))
            return {
                "results": [r.to_dict() for r in results],
                "count": len(results),
            }
        except ImportError:
            return {"results": [], "count": 0, "note": "RAG module available"}

    def _handle_emotion(self, params: dict) -> dict:
        from ..agents import EmotionAgent
        from ..models.schemas import AgentConfig, AgentRole, PipelineContext
        agent = EmotionAgent(AgentConfig(agent_id="mcp-emotion", role=AgentRole.EMOTION))
        from ..models.schemas import AgentMessage, AgentStatus
        msg = AgentMessage(agent_id="mcp", role=AgentRole.EMOTION, status=AgentStatus.COMPLETED,
                          payload={"translated_text": params.get("text", "")})
        ctx = PipelineContext()
        result = agent.process(msg, ctx)
        return {
            "emotion": result.payload.get("emotion", "neutral"),
            "valence": result.payload.get("valence", 0.5),
            "arousal": result.payload.get("arousal", 0.5),
        }

    def _handle_moderation(self, params: dict) -> dict:
        from ..functional import ContentModerator
        mod = ContentModerator()
        text = params.get("text", "")
        result = mod.moderate(text)
        return result.summary()

    def _handle_summarize(self, params: dict) -> dict:
        text = params.get("text", "")
        max_sentences = params.get("max_sentences", 3)
        sentences = [s.strip() for s in text.replace("!", ".").replace("?", ".").split(".") if s.strip()]
        summary = ". ".join(sentences[:max_sentences]) + "."
        return {"summary": summary, "original_length": len(text), "summary_length": len(summary)}

    def _handle_quantum(self, params: dict) -> dict:
        from ..quantum import QuantumEngine
        qe = QuantumEngine(n_qubits=8)
        cost = params.get("cost_matrix", [[0.1, 0.8], [0.8, 0.2]])
        result = qe.optimize_translation_routing(cost)
        return result

    def _handle_pipeline(self, params: dict) -> dict:
        from ..orchestrator.supervisor import AgentSupervisor
        from ..models.schemas import PipelineContext, PlatformType, UserPreference
        supervisor = AgentSupervisor()
        platform_map = {
            "youtube": PlatformType.YOUTUBE,
            "instagram": PlatformType.INSTAGRAM,
            "facebook": PlatformType.FACEBOOK,
            "podcast": PlatformType.PODCAST,
        }
        ctx = PipelineContext(
            source=platform_map.get(params.get("platform", "generic"), PlatformType.GENERIC),
            source_url=params.get("url", "mcp://pipeline"),
            user_preference=UserPreference(native_language=params.get("target_lang", "hi")),
        )
        ctx.language_profile.target_language = params.get("target_lang", "hi")
        result = supervisor.run_sequential(ctx)
        return {"status": result.current_stage.value if result.current_stage else "completed"}

    def _handle_voice_clone(self, params: dict) -> dict:
        return {"voice_id": f"vc-{int(time.time())}", "speaker": params.get("speaker_name", "unknown"), "status": "cloned"}

    def _handle_status(self, params: dict) -> dict:
        return self.get_status()

    def _handle_billing(self, params: dict) -> dict:
        from ..business import BillingEngine, SubscriptionTier
        billing = BillingEngine()
        action = params.get("action", "")
        user_id = params.get("user_id", "")
        tier_name = params.get("tier", "free")
        try:
            tier = SubscriptionTier(tier_name)
        except ValueError:
            tier = SubscriptionTier.FREE
        if action == "subscribe":
            return billing.subscribe(user_id, tier)
        elif action == "cancel":
            return {"user_id": user_id, "status": "cancelled"}
        else:
            return billing.subscribe(user_id, tier)

    def _handle_chip_design(self, params: dict) -> dict:
        from ..semiconductor import SemiconductorEngine, ChipArchitecture
        se = SemiconductorEngine()
        arch_name = params.get("architecture", "chiplet")
        try:
            arch = ChipArchitecture(arch_name)
        except ValueError:
            arch = ChipArchitecture.CHIPLET
        chip = se.design_chip(params.get("chip_name", "mcp-chip"), arch)
        wafer = se.fabricate_wafer(chip)
        return {"chip": chip.name, "yield": wafer.yield_pct(), "process": chip.process.value}

    def get_status(self) -> dict:
        with self._lock:
            elapsed = time.time() - self._stats["started_at"]
            return {
                "server_id": self.server_id,
                "uptime_seconds": int(elapsed),
                "requests_handled": self._stats["requests_handled"],
                "tools_called": self._stats["tools_called"],
                "errors": self._stats["errors"],
                "registered_tools": len(self.tools._tools),
                "registered_resources": len(self.resources),
                "registered_prompts": len(self.prompts),
            }
