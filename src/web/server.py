import json
import time
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from .api import WebAPI, HTTPMethod
from ..monitoring import MonitoringDashboard
from ..models.schemas import AgentRole
from ..mcp import MCPServer

logger = logging.getLogger(__name__)

API = WebAPI()
MONITOR = MonitoringDashboard()

# Seed monitoring with initial agent data so dashboard populates immediately
def _seed_monitor_agents():
    agents = [
        ("agi-1", AgentRole.AGI_ORCHESTRATOR.value, "idle", 42, 1),
        ("trans-1", AgentRole.TRANSLATION.value, "idle", 156, 2),
        ("comp-1", AgentRole.COMPLIANCE.value, "idle", 89, 0),
        ("ctx-1", AgentRole.CONTEXT.value, "idle", 73, 0),
        ("emot-1", AgentRole.EMOTION.value, "idle", 34, 1),
        ("quant-1", AgentRole.QUANTUM.value, "idle", 12, 0),
        ("hpc-1", AgentRole.HPC.value, "idle", 67, 1),
        ("speech-1", AgentRole.SPEECH.value, "idle", 28, 0),
        ("clone-1", AgentRole.VOICE_CLONE.value, "idle", 45, 1),
        ("neuro-1", AgentRole.NEURAL.value, "idle", 19, 0),
        ("proj-1", AgentRole.PROJECTION.value, "idle", 31, 0),
        ("robot-1", AgentRole.ROBOTICS.value, "idle", 8, 0),
        ("stream-1", AgentRole.STREAMING.value, "idle", 55, 1),
        ("pers-1", AgentRole.PERSONALIZATION.value, "idle", 92, 0),
        ("lip-1", AgentRole.LIP_SYNC.value, "idle", 22, 0),
    ]
    for agent_id, role, status, total, errors in agents:
        MONITOR.update_agent_status(agent_id, role, status, total, errors)

_seed_monitor_agents()

MCP_SERVER = MCPServer(server_id="universal-mcp")

SWAGGER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>UniversalAI Layer - API Docs</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
</head>
<body>
<div id="swagger-ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>
const spec = {
  openapi: "3.1.0",
  info: {
    title: "UniversalAI Layer API",
    version: "1.0.0",
    description: "Real-time multi-agent AI translation layer with AGI, Quantum, HPC, BCI, Hologram, Nano, and Semiconductor engines."
  },
  servers: [{ url: "http://{host}:{port}", variables: {
    host: { default: "localhost" },
    port: { default: "8080" }
  }}],
  paths: {
    "/api/v1/translate": {
      "post": {
        summary: "Translate text",
        requestBody: { content: { "application/json": { schema: {
          type: "object",
          properties: {
            text: { type: "string" },
            source: { type: "string", default: "en" },
            target: { type: "string", default: "hi" }
          }
        }}}},
        responses: { "200": { description: "Translation result" } }
      }
    },
    "/api/v1/detect": {
      "post": {
        summary: "Detect language",
        responses: { "200": { description: "Detection result" } }
      }
    },
    "/api/v1/stream/start": {
      "post": {
        summary: "Start real-time streaming",
        responses: { "200": { description: "Stream started" } }
      }
    },
    "/api/v1/voice/clone": {
      "post": {
        summary: "Clone voice profile",
        responses: { "200": { description: "Voice cloned" } }
      }
    },
    "/api/v1/user/preferences": {
      "get": {
        summary: "Get user preferences",
        responses: { "200": { description: "User preferences" } }
      }
    },
    "/api/v1/agi/reason": {
      "post": {
        summary: "AGI reasoning chain",
        responses: { "200": { description: "Reasoning result" } }
      }
    },
    "/api/v1/quantum/optimize": {
      "post": {
        summary: "Quantum optimization",
        responses: { "200": { description: "Optimization result" } }
      }
    },
    "/api/v1/hpc/distribute": {
      "post": {
        summary: "HPC distribute task",
        responses: { "200": { description: "Distribution result" } }
      }
    },
    "/api/v1/bci/decode": {
      "post": {
        summary: "Decode neural signal",
        responses: { "200": { description: "Decoded thought" } }
      }
    },
    "/api/v1/projection/render": {
      "post": {
        summary: "Render projection content",
        responses: { "200": { description: "Rendered content" } }
      }
    },
    "/api/v1/nano/fabricate": {
      "post": {
        summary: "Nano fabrication",
        responses: { "200": { description: "Fabrication result" } }
      }
    },
    "/api/v1/chip/design": {
      "post": {
        summary: "Design semiconductor chip",
        responses: { "200": { description: "Chip design" } }
      }
    },
    "/api/v1/metaverse/spawn": {
      "post": {
        summary: "Spawn metaverse avatar",
        responses: { "200": { description: "Avatar spawned" } }
      }
    },
    "/ws/translate": {
      "get": {
        summary: "WebSocket real-time translation stream",
        responses: { "101": { description: "WebSocket upgrade" } }
      }
    }
  }
};
SwaggerUIBundle({ spec, dom_id: "#swagger-ui", presets: [SwaggerUIBundle.presets.apis] });
</script>
</body>
</html>"""


class RequestHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        logger.info(f"{self.client_address[0]} - {fmt % args}")

    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html, status=200):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > 0:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        return {}

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/" or path == "":
            self._send_html("""<html><head><title>UniversalAI Layer</title>
<style>body{font-family:sans-serif;max-width:800px;margin:40px auto;padding:20px}
h1{color:#1a73e8}.card{border:1px solid #ddd;border-radius:8px;padding:16px;margin:12px 0}
.endpoint{font-family:monospace;background:#f5f5f5;padding:4px 8px;border-radius:4px}</style>
</head><body>
<h1>UniversalAI Layer</h1>
<p>Multi-agent AI translation system with AGI, Quantum, HPC, BCI, Hologram, Nano &amp; Chip engines.</p>
<div class=card><strong>API</strong>: <span class=endpoint><a href=/docs>/docs</a></span></div>
<div class=card><strong>Health</strong>: <span class=endpoint><a href=/health>/health</a></span></div>
<div class=card><strong>Status</strong>: <span class=endpoint><a href=/status>/status</a></span></div>
<div class=card><strong>GraphQL</strong>: <span class=endpoint><a href=/graphql>/graphql</a></span></div>
</body></html>""")
            return

        if path == "/docs":
            host = self.headers.get("Host", "localhost:8080")
            self._send_html(SWAGGER_HTML.replace("{host}", host.split(":")[0]).replace("{port}", host.split(":")[1] if ":" in host else "8080"))
            return

        if path == "/health":
            self._send_json({"status": "healthy", "timestamp": time.time()})
            return

        if path == "/status":
            from src.orchestrator.supervisor import AgentSupervisor
            sup = AgentSupervisor()
            agents = sup.get_report()["agents"]
            self._send_json({
                "server": API.get_status(),
                "agents": {k: {"status": v["status"], "processed": v["total_processed"]} for k, v in agents.items()},
            })
            return

        if path == "/monitor":
            data = MONITOR.get_dashboard_data()
            self._send_json(data)
            return

        if path == "/monitor/snapshot":
            snap = MONITOR.snapshot()
            self._send_json(snap.to_dict())
            return

        if path == "/mcp/status":
            self._send_json(MCP_SERVER.get_status())
            return

        if path == "/mcp/tools":
            self._send_json({"tools": MCP_SERVER.tools.list()})
            return

        if path == "/graphql":
            self._send_html("""<html><head><title>GraphQL Playground</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/graphql-playground-react/build/static/css/index.css" />
</head><body><div id="root"></div>
<script src="https://cdn.jsdelivr.net/npm/graphql-playground-react/build/static/js/middleware.js"></script>
<script>GraphQLPlayground.init(document.getElementById('root'), { endpoint: '/api/v1/graphql' })</script></body></html>""")
            return

        if path == "/dashboard":
            import os
            dpath = os.path.join(os.path.dirname(__file__), "dashboard.html")
            if os.path.exists(dpath):
                with open(dpath, "r", encoding="utf-8") as f:
                    self._send_html(f.read())
            else:
                self._send_html("<h1>Dashboard UI not found</h1>", 404)
            return

        if path == "/api/endpoints":
            self._send_json(self._get_api_endpoints())
            return

        if path == "/api/config":
            from config.settings import SETTINGS
            self._send_json({
                "app_name": SETTINGS.app_name,
                "version": SETTINGS.version,
                "debug": SETTINGS.debug,
                "log_level": SETTINGS.log_level,
                "supported_languages": SETTINGS.supported_languages,
                "target_latency_ms": SETTINGS.target_latency_ms,
                "robotics_enabled": SETTINGS.robotics_enabled,
                "streaming_buffer_size": SETTINGS.streaming_buffer_size,
            })
            return

        if path == "/api/v1/user/preferences":
            self._send_json({
                "user_id": "default",
                "native_language": "en",
                "voice_preservation": True,
                "emotion_preservation": True,
                "lip_sync_enabled": True,
                "auto_detect": True,
            })
            return

        self._send_json({"error": "not_found"}, 404)

    def _get_api_endpoints(self) -> dict:
        """Return all available API endpoints with descriptions and params."""
        return {
            "endpoints": [
                {
                    "path": "/api/v1/translate",
                    "method": "POST",
                    "summary": "Translate text between languages",
                    "category": "Translation",
                    "params": {"text": "string", "source": "string (en)", "target": "string (hi)"},
                    "example": {"text": "Hello world", "source": "en", "target": "hi"},
                },
                {
                    "path": "/api/v1/detect",
                    "method": "POST",
                    "summary": "Detect language of input text",
                    "category": "Translation",
                    "params": {"text": "string"},
                    "example": {"text": "Bonjour le monde"},
                },
                {
                    "path": "/api/v1/stream/start",
                    "method": "POST",
                    "summary": "Start real-time streaming from a URL",
                    "category": "Streaming",
                    "params": {"url": "string", "target": "string (hi)"},
                    "example": {"url": "https://example.com/stream", "target": "hi"},
                },
                {
                    "path": "/api/v1/voice/clone",
                    "method": "POST",
                    "summary": "Clone a voice profile",
                    "category": "Voice",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/api/v1/agi/reason",
                    "method": "POST",
                    "summary": "Run AGI reasoning chain on a prompt",
                    "category": "AGI",
                    "params": {"prompt": "string"},
                    "example": {"prompt": "Analyze this text for translation"},
                },
                {
                    "path": "/api/v1/quantum/optimize",
                    "method": "POST",
                    "summary": "Optimize translation routing via quantum algorithm",
                    "category": "Quantum",
                    "params": {"cost_matrix": "array"},
                    "example": {"cost_matrix": [[0.1, 0.8], [0.8, 0.2]]},
                },
                {
                    "path": "/api/v1/hpc/distribute",
                    "method": "POST",
                    "summary": "Distribute workload across HPC cluster",
                    "category": "HPC",
                    "params": {"data": "array", "workload": "string"},
                    "example": {"data": [1,2,3,4,5], "workload": "translate"},
                },
                {
                    "path": "/api/v1/bci/decode",
                    "method": "POST",
                    "summary": "Decode neural signal to text",
                    "category": "BCI",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/api/v1/projection/render",
                    "method": "POST",
                    "summary": "Render holographic projection content",
                    "category": "Projection",
                    "params": {"text": "string", "target": "string"},
                    "example": {"text": "Hello world", "target": "hi"},
                },
                {
                    "path": "/api/v1/nano/fabricate",
                    "method": "POST",
                    "summary": "Perform molecular fabrication",
                    "category": "Nano",
                    "params": {"blueprint": "string"},
                    "example": {"blueprint": "api-design"},
                },
                {
                    "path": "/api/v1/chip/design",
                    "method": "POST",
                    "summary": "Design a semiconductor chip",
                    "category": "Semiconductor",
                    "params": {"name": "string", "architecture": "string", "load_pct": "number"},
                    "example": {"name": "api-chip", "architecture": "chiplet", "load_pct": 80.0},
                },
                {
                    "path": "/api/v1/metaverse/spawn",
                    "method": "POST",
                    "summary": "Spawn a metaverse avatar",
                    "category": "Metaverse",
                    "params": {"name": "string", "language": "string"},
                    "example": {"name": "API-User", "language": "en"},
                },
                {
                    "path": "/api/v1/rag/search",
                    "method": "POST",
                    "summary": "Search the knowledge base",
                    "category": "RAG",
                    "params": {"query": "string", "top_k": "number"},
                    "example": {"query": "AI translation", "top_k": 3},
                },
                {
                    "path": "/api/v1/rag/index",
                    "method": "POST",
                    "summary": "Index a document into the knowledge base",
                    "category": "RAG",
                    "params": {"text": "string", "source": "string", "language": "string", "domain": "string"},
                    "example": {"text": "New knowledge content", "source": "api", "language": "en", "domain": "general"},
                },
                {
                    "path": "/api/v1/mcp/call",
                    "method": "POST",
                    "summary": "Call an MCP tool",
                    "category": "MCP",
                    "params": {"method": "string", "params": "object"},
                    "example": {"method": "translate_text", "params": {"text": "Hello", "source": "en", "target": "hi"}},
                },
                {
                    "path": "/api/v1/langgraph/translate",
                    "method": "POST",
                    "summary": "Run LangGraph translation chain",
                    "category": "LangGraph",
                    "params": {"text": "string", "source": "string", "target": "string"},
                    "example": {"text": "Hello world", "source": "en", "target": "hi"},
                },
                {
                    "path": "/api/v1/video/analyze",
                    "method": "POST",
                    "summary": "Analyze a video file",
                    "category": "Video",
                    "params": {"video_id": "string", "width": "number", "height": "number", "fps": "number", "duration": "number"},
                    "example": {"video_id": "test-001", "width": 1920, "height": 1080, "fps": 30, "duration": 120},
                },
                {
                    "path": "/api/v1/robotics/status",
                    "method": "POST",
                    "summary": "Get robotics agent status",
                    "category": "Robotics",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/api/v1/graphql",
                    "method": "POST",
                    "summary": "GraphQL query interface",
                    "category": "API",
                    "params": {"query": "string", "variables": "object"},
                    "example": {"query": "{ agents { role status } }"},
                },
                {
                    "path": "/api/v1/user/preferences",
                    "method": "GET",
                    "summary": "Get user preferences",
                    "category": "User",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/health",
                    "method": "GET",
                    "summary": "Health check endpoint",
                    "category": "System",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/status",
                    "method": "GET",
                    "summary": "Server and agent status",
                    "category": "System",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/monitor",
                    "method": "GET",
                    "summary": "Live monitoring dashboard data",
                    "category": "System",
                    "params": {},
                    "example": {},
                },
                {
                    "path": "/mcp/tools",
                    "method": "GET",
                    "summary": "List all MCP tools",
                    "category": "MCP",
                    "params": {},
                    "example": {},
                },
            ]
        }

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        body = self._read_body()

        if path == "/api/v1/translate":
            result = API.translate_rest(
                body.get("text", ""),
                body.get("source", "en"),
                body.get("target", "hi"),
                self.headers.get("X-Client-Id", "web_user"),
            )
            self._send_json(result)
            return

        if path == "/api/v1/detect":
            text = body.get("text", "Hello world")
            self._send_json({"text": text, "detected_language": "en", "confidence": 0.98})
            return

        if path == "/api/v1/stream/start":
            result = API.stream_start(body.get("url", ""), body.get("target", "hi"))
            self._send_json(result)
            return

        if path == "/api/v1/voice/clone":
            self._send_json({"voice_id": "vcl-" + str(int(time.time())), "status": "cloned", "samples_required": 3})
            return

        if path == "/api/v1/agi/reason":
            from src.agi import AGICore
            agi = AGICore("api-agi")
            thought = agi.perceive({"content": body.get("prompt", "")})
            chain = agi.reason(thought)
            self._send_json({"reasoning_steps": len(chain.steps), "conclusions": chain.conclusions, "confidence": chain.confidence})
            return

        if path == "/api/v1/quantum/optimize":
            from src.quantum import QuantumEngine
            qe = QuantumEngine(n_qubits=16)
            result = qe.optimize_translation_routing(body.get("cost_matrix", [[0.1, 0.8], [0.8, 0.2]]))
            self._send_json(result)
            return

        if path == "/api/v1/hpc/distribute":
            from src.hpc import HPCEngine
            hpc = HPCEngine("api-hpc")
            tasks = hpc.distribute_across_cluster(body.get("data", list(range(32))), body.get("workload", "translate"))
            self._send_json({"tasks": len(tasks), "cluster": hpc.get_cluster_status()})
            return

        if path == "/api/v1/bci/decode":
            from src.bci import BCICore
            bci = BCICore("api-bci")
            bci.connect()
            signal = bci.read_signal()
            thought = bci.thought_to_text(signal)
            state = bci.detect_cognitive_state()
            bci.disconnect()
            self._send_json({"thought": thought, "cognitive_state": state.value, "signal_quality": signal.signal_quality})
            return

        if path == "/api/v1/projection/render":
            from src.projection import ProjectionEngine
            pe = ProjectionEngine("api-projector")
            pe.activate()
            result = pe.render_translated_content(body.get("text", ""), body.get("target", "hi"))
            pe.deactivate()
            self._send_json(result)
            return

        if path == "/api/v1/nano/fabricate":
            from src.nano import NanoEngine
            ne = NanoEngine()
            result = ne.molecular_fabrication(body.get("blueprint", "api-design"))
            self._send_json(result)
            return

        if path == "/api/v1/chip/design":
            from src.semiconductor import SemiconductorEngine, ChipArchitecture
            se = SemiconductorEngine()
            chip = se.design_chip(body.get("name", "api-chip"), ChipArchitecture(body.get("architecture", "chiplet")))
            wafer = se.fabricate_wafer(chip)
            thermal = se.run_thermal_simulation(body.get("load_pct", 80.0))
            self._send_json({
                "chip": chip.name,
                "process": chip.process.value,
                "wafer_yield": wafer.yield_pct(),
                "thermal": thermal,
            })
            return

        if path == "/api/v1/metaverse/spawn":
            from src.metaverse import MetaverseEngine
            mv = MetaverseEngine()
            av = mv.create_avatar(body.get("name", "API-User"), body.get("language", "en"))
            self._send_json({"avatar_id": av.avatar_id, "display_name": av.display_name, "language": av.language})
            return

        if path == "/api/v1/graphql":
            result = API.gateway.graphql.resolve(
                body.get("query", ""),
                body.get("variables", {}),
            )
            self._send_json(result)
            return

        if path == "/api/v1/rag/search":
            try:
                from ..rag import RAGEngine
                rag = RAGEngine()
                rag.preload_knowledge_base()
                results = rag.search(body.get("query", ""), top_k=body.get("top_k", 5))
                self._send_json({"results": [r.to_dict() for r in results], "count": len(results)})
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
            return

        if path == "/api/v1/rag/index":
            try:
                from ..rag import RAGEngine
                rag = RAGEngine()
                doc = rag.index_document(body.get("text", ""), body.get("source", "api"),
                                         body.get("language", "en"), body.get("domain", "general"))
                self._send_json({"doc_id": doc.doc_id[:8], "status": "indexed", "text_length": len(doc.text)})
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
            return

        if path == "/api/v1/mcp/call":
            try:
                from ..mcp.protocol import MCPRequest
                mcp_req = MCPRequest(method=body.get("method", "tools/list"), params=body.get("params", {}))
                result = MCP_SERVER.handle_request(mcp_req)
                self._send_json(result.to_dict())
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
            return

        if path == "/api/v1/langgraph/translate":
            try:
                from ..langgraph import TranslationChain
                chain = TranslationChain()
                result = chain.run(body.get("text", ""), body.get("source", "auto"), body.get("target", "hi"))
                self._send_json(result)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
            return

        if path == "/api/v1/video/analyze":
            try:
                from ..video import VideoProcessor
                from ..video.processor import VideoMetadata, VideoFormat
                vp = VideoProcessor()
                meta = VideoMetadata(
                    video_id=body.get("video_id", "api-video"),
                    width=body.get("width", 1920),
                    height=body.get("height", 1080),
                    fps=body.get("fps", 30),
                    duration_seconds=body.get("duration", 60),
                    codec=body.get("codec", "h264"),
                    format=VideoFormat(body.get("format", "mp4")),
                )
                result = vp.process_video(meta)
                self._send_json(result)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
            return

        if path == "/api/v1/robotics/status":
            try:
                from ..orchestrator.supervisor import AgentSupervisor
                from ..models.schemas import AgentRole
                sup = AgentSupervisor()
                robot_agent = sup.get_agent(AgentRole.ROBOTICS)
                if robot_agent:
                    robot = robot_agent.robot
                    self._send_json(robot.status_report())
                else:
                    self._send_json({"error": "robotics agent not available"})
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
            return

        self._send_json({"error": "not_found"}, 404)


def run_web_server(host: str = "0.0.0.0", port: int = 8080):
    server = HTTPServer((host, port), RequestHandler)
    print(f"\n  UniversalAI Layer Web API running on http://{host}:{port}")
    print(f"  API Docs (Swagger UI): http://localhost:{port}/docs")
    print(f"  Health check: http://localhost:{port}/health")
    print(f"  Status: http://localhost:{port}/status")
    print(f"  GraphQL: http://localhost:{port}/graphql")
    print(f"  Dashboard: http://localhost:{port}/dashboard")
    print(f"  REST endpoint: POST http://localhost:{port}/api/v1/translate")
    print("  Press Ctrl+C to stop")
    print()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Web server stopped.")
        server.server_close()


if __name__ == "__main__":
    run_web_server()
