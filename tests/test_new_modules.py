"""
Tests for new modules — RAG, MCP, Video, Translation Engine, Robotics Agent, LangGraph, Monitoring.
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


# ─── RAG System Tests ───────────────────────────────────────────────

def test_rag_engine_initialization():
    from src.rag import RAGEngine
    rag = RAGEngine("test-rag")
    assert rag.name == "test-rag"
    assert rag.embedder.get_dimension() == 384
    assert rag.vector_db.get_stats()["name"] == "test-rag-db"


def test_rag_index_and_search():
    from src.rag import RAGEngine
    rag = RAGEngine()
    doc = rag.index_document("Real-time AI translation preserves voice, emotion, and lip sync.",
                              source="docs", language="en", domain="system")
    assert doc.doc_id is not None
    assert len(doc.text) > 0

    results = rag.search("AI translation", top_k=5)
    assert len(results) >= 1
    assert results[0].score > 0


def test_rag_augment_translation():
    from src.rag import RAGEngine
    rag = RAGEngine()
    rag.preload_knowledge_base()
    augmented = rag.augment_translation("Translate this video to Hindi", "en", "hi", "general")
    assert augmented["source_language"] == "en"
    assert augmented["target_language"] == "hi"
    assert "terminology_hints" in augmented


def test_rag_search_filters():
    from src.rag import RAGEngine
    rag = RAGEngine()
    rag.index_document("Business analytics and subscription plans", language="en", domain="business")
    rag.index_document("Quantum computing with QAOA algorithms", language="en", domain="technology")
    results = rag.search("analytics", filters={"domain": "business"})
    assert len(results) >= 1


def test_rag_preload_knowledge():
    from src.rag import RAGEngine
    rag = RAGEngine()
    rag.preload_knowledge_base()
    assert rag.vector_db.get_stats()["indexed_docs"] >= 5


def test_embedding_model():
    from src.rag.embeddings import EmbeddingModel, EmbeddingProvider
    model = EmbeddingModel(model_name="test-model", provider=EmbeddingProvider.SIMULATED, dimension=128)
    model.load()
    assert model.is_loaded
    emb = model.encode("Hello world")
    assert len(emb) == 128
    batch = model.encode_batch(["Hello", "World"])
    assert len(batch) == 2


def test_vector_database():
    from src.rag.core import VectorDatabase, EmbeddingManager, Document
    db = VectorDatabase("test-vdb")
    embedder = EmbeddingManager(dimension=64)
    doc = Document(text="Test document content for indexing", source="test", language="en")
    chunks = db.index_document(doc, embedder, chunk_size=10, overlap=2)
    assert len(chunks) >= 1
    assert db.get_stats()["indexed_docs"] == 1


def test_semantic_retriever():
    from src.rag.core import VectorDatabase, EmbeddingManager, SemanticRetriever, Document
    db = VectorDatabase("test-sr")
    embedder = EmbeddingManager(64)
    doc = Document(text="Semantic search test document", source="test", language="en")
    db.index_document(doc, embedder)
    retriever = SemanticRetriever(db, embedder)
    result = retriever.retrieve_with_context("search test", top_k=3)
    assert "context" in result
    assert result["result_count"] >= 1


# ─── MCP Server Tests ───────────────────────────────────────────────

def test_mcp_protocol():
    from src.mcp.protocol import MCPMessage, MCPResponse, MCPRequest, MCPErrorCode, MCPRole
    msg = MCPMessage(role=MCPRole.USER, content="Hello")
    assert msg.role == MCPRole.USER
    resp = MCPResponse.ok({"result": "done"})
    assert resp.success
    err_resp = MCPResponse.error(MCPErrorCode.TOOL_EXECUTION_ERROR, "Something failed")
    assert not err_resp.success
    req = MCPRequest(method="tools/list")
    assert req.method == "tools/list"


def test_mcp_server_initialization():
    from src.mcp import MCPServer
    server = MCPServer("test-mcp")
    assert server.server_id == "test-mcp"
    assert len(server.tools._tools) >= 10


def test_mcp_tools_list():
    from src.mcp import MCPServer
    server = MCPServer()
    tools = server.tools.list()
    names = [t["name"] for t in tools]
    assert "translate_text" in names
    assert "search_knowledge" in names
    assert "analyze_emotion" in names
    assert "get_system_status" in names


def test_mcp_tool_call():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="tools/call", params={"name": "get_system_status", "arguments": {}})
    resp = server.handle_request(req)
    assert resp.success
    assert "server_id" in resp.data


def test_mcp_tool_translate():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="tools/call", params={"name": "translate_text", "arguments": {"text": "Hello", "target_lang": "hi"}})
    resp = server.handle_request(req)
    assert resp.success
    assert "translated_text" in resp.data


def test_mcp_resources():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="resources/list")
    resp = server.handle_request(req)
    assert resp.success
    assert len(resp.data["resources"]) >= 4


def test_mcp_prompts():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="prompts/list")
    resp = server.handle_request(req)
    assert resp.success
    assert len(resp.data["prompts"]) >= 3


def test_mcp_health():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="system/health")
    resp = server.handle_request(req)
    assert resp.success
    assert resp.data["status"] == "healthy"


def test_mcp_tool_moderation():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="tools/call", params={"name": "moderate_content", "arguments": {"text": "Clean text"}})
    resp = server.handle_request(req)
    assert resp.success


def test_mcp_tool_search():
    from src.mcp import MCPServer, MCPRequest
    server = MCPServer()
    req = MCPRequest(method="tools/call", params={"name": "search_knowledge", "arguments": {"query": "AI translation"}})
    resp = server.handle_request(req)
    assert resp.success


# ─── Video Processing Tests ─────────────────────────────────────────

def test_video_processor_init():
    from src.video import VideoProcessor
    vp = VideoProcessor()
    assert vp.extractor is not None
    assert vp.scene_detector is not None
    assert vp.analyzer is not None


def test_video_processor_analysis():
    from src.video import VideoProcessor
    from src.video.processor import VideoMetadata, VideoFormat
    vp = VideoProcessor()
    meta = VideoMetadata(
        video_id="test-vid-001",
        width=1920, height=1080, fps=30,
        duration_seconds=120, codec="h264",
        format=VideoFormat.MP4, bitrate_kbps=5000,
    )
    result = vp.process_video(meta)
    assert result["metadata"]["resolution"] == "1920x1080"
    assert result["scenes_detected"] >= 1
    assert "quality_assessment" in result
    assert "motion_analysis" in result


def test_video_frame_extraction():
    from src.video.processor import FrameExtractor, VideoMetadata, VideoFormat
    extractor = FrameExtractor(extract_interval_frames=15)
    meta = VideoMetadata(video_id="test", width=1920, height=1080, fps=30, duration_seconds=10, format=VideoFormat.MP4)
    frames = extractor.extract_frames(meta)
    assert len(frames) > 0
    assert frames[0].index >= 0


def test_video_scene_detection():
    from src.video.processor import SceneDetector, VideoMetadata, VideoFormat
    detector = SceneDetector(threshold=0.3, min_scene_duration_frames=15)
    meta = VideoMetadata(video_id="test", fps=30, duration_seconds=60, format=VideoFormat.MP4)
    scenes = detector.detect_scenes(meta)
    assert len(scenes) >= 1
    assert scenes[0].start_time >= 0


def test_video_quality_assessment():
    from src.video.processor import VideoAnalyzer, VideoMetadata, VideoFormat
    analyzer = VideoAnalyzer()
    meta = VideoMetadata(width=3840, height=2160, fps=60, bitrate_kbps=20000, format=VideoFormat.MP4)
    quality = analyzer.estimate_quality(meta)
    assert quality["quality_score"] >= 0.5


def test_video_codec_analysis():
    from src.video.codec import VideoCodec, CodecType
    from src.video.processor import VideoMetadata, VideoFormat
    codec = VideoCodec()
    meta = VideoMetadata(codec="h264", duration_seconds=300, format=VideoFormat.MP4)
    analysis = codec.analyze_codec(meta)
    assert analysis["current_codec"] == "h264"
    assert len(analysis["recommendations"]) >= 1


def test_compression_engine():
    from src.video.codec import CompressionEngine, CodecType
    from src.video.processor import VideoMetadata, VideoFormat
    comp = CompressionEngine()
    meta = VideoMetadata(bitrate_kbps=5000, duration_seconds=120, format=VideoFormat.MP4)
    est = comp.estimate_compression(meta, CodecType.H265)
    assert est["savings_percent"] > 0


# ─── Translation Engine Tests ───────────────────────────────────────

def test_translation_engine_init():
    from src.translation import TranslationEngine
    engine = TranslationEngine()
    assert "universal-nmt-v2" in engine.models
    stats = engine.get_stats()
    assert stats["total_requests"] == 0


def test_translation_engine_translate():
    from src.translation import TranslationEngine, TranslationRequest
    engine = TranslationEngine()
    req = TranslationRequest(source_text="Hello world", source_lang="en", target_lang="hi")
    resp = engine.translate(req)
    assert resp.translated_text != ""
    assert resp.confidence > 0
    assert resp.latency_ms >= 0


def test_translation_engine_batch():
    from src.translation import TranslationEngine, TranslationRequest
    engine = TranslationEngine()
    requests = [
        TranslationRequest(source_text="Hello", source_lang="en", target_lang="es"),
        TranslationRequest(source_text="Goodbye", source_lang="en", target_lang="fr"),
    ]
    results = engine.translate_batch(requests)
    assert len(results) == 2
    for r in results:
        assert r.translated_text != ""


def test_translation_engine_cache():
    from src.translation import TranslationEngine, TranslationRequest
    engine = TranslationEngine()
    req1 = TranslationRequest(source_text="Cache test", source_lang="en", target_lang="hi")
    resp1 = engine.translate(req1)
    resp2 = engine.translate(req1)
    assert resp1.translated_text == resp2.translated_text
    assert engine.get_stats()["cache_hits"] >= 1


def test_nmt_model():
    from src.translation.engine import NMTModel, ModelBackend, TranslationQuality
    model = NMTModel(model_id="test-nmt", backend=ModelBackend.SIMULATED)
    model.load()
    assert model.is_loaded
    results = model.translate_batch(["Hello", "World"], "en", "hi")
    assert len(results) == 2


def test_translation_pipeline():
    from src.translation.engine import TranslationPipeline, NMTModel, LanguageModelInterface
    pipeline = TranslationPipeline()
    nmt = NMTModel(model_id="pipe-nmt")
    nmt.load()
    llm = LanguageModelInterface()
    result = pipeline.run("Hello world", "en", "hi", nmt, llm)
    assert "translated_text" in result
    assert result["confidence"] > 0
    assert len(result["stages"]) == 5


# ─── Robotics Agent Tests ───────────────────────────────────────────

def test_robotics_agent_init():
    from src.agents import RoboticsAgent
    from src.models.schemas import AgentConfig, AgentRole
    config = AgentConfig(agent_id="robot-test-1", role=AgentRole.ROBOTICS, parameters={"device_id": "test-robot"})
    agent = RoboticsAgent(config)
    assert agent.robot.device_id == "test-robot"


def test_robotics_agent_process():
    from src.agents import RoboticsAgent
    from src.models.schemas import AgentConfig, AgentRole, AgentMessage, AgentStatus, PipelineContext, PlatformType, UserPreference
    config = AgentConfig(agent_id="robot-test-2", role=AgentRole.ROBOTICS)
    agent = RoboticsAgent(config)
    msg = AgentMessage(agent_id="test", role=AgentRole.ROBOTICS, status=AgentStatus.COMPLETED,
                       payload={"transcript": "Hello world", "translated_text": "[Hindi] Hello world"})
    ctx = PipelineContext(source=PlatformType.YOUTUBE, user_preference=UserPreference(native_language="hi"))
    ctx.language_profile.target_language = "hi"
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "device_id" in result.payload
    assert "battery_level" in result.payload
    assert "edge_processing" in result.payload


def test_robotics_role_in_enum():
    from src.models.schemas import AgentRole
    assert hasattr(AgentRole, "ROBOTICS")
    assert AgentRole.ROBOTICS.value == "robotics"


# ─── LangGraph Tests ────────────────────────────────────────────────

def test_langgraph_init():
    from src.langgraph import AgentGraph, AgentNode, AgentEdge, NodeType
    graph = AgentGraph("test-graph")
    graph.add_node("start", node_type=NodeType.INPUT)
    graph.add_node("process", node_type=NodeType.AGENT)
    graph.add_node("end", node_type=NodeType.OUTPUT)
    graph.set_entry_point("start")
    graph.add_edge("start", "process")
    graph.add_edge("process", "end")
    assert graph.get_status()["nodes"] == 3
    assert graph.get_status()["edges"] == 2


def test_langgraph_executor():
    from src.langgraph import AgentGraph, GraphExecutor, GraphState, NodeType
    graph = AgentGraph("exec-test")
    def handler(state):
        return {"result": "processed", "value": state.get("input", 0) * 2}
    graph.add_node("start", handler, NodeType.AGENT)
    graph.set_entry_point("start")
    executor = GraphExecutor(graph)
    state = GraphState(data={"input": 21})
    result = executor.execute(state)
    assert result.get("result") == "processed"
    assert result.get("value") == 42


def test_translation_chain():
    from src.langgraph import TranslationChain
    chain = TranslationChain()
    result = chain.run("Hello world", "en", "hi")
    assert "translated_text" in result
    assert result["status"] in ("translated", "quality_checked", "post_processed")


def test_analysis_chain():
    from src.langgraph import AnalysisChain
    chain = AnalysisChain()
    result = chain.run("This is absolutely amazing! Great work everyone!")
    assert result["sentiment"] == "positive"
    assert result["word_count"] > 0


def test_moderation_chain():
    from src.langgraph import ModerationChain
    chain = ModerationChain()
    result = chain.run("This is clean content")
    assert result["passed"] is True
    assert result["action"] == "allow"


def test_moderation_chain_flags():
    from src.langgraph import ModerationChain
    chain = ModerationChain()
    result = chain.run("This contains a badword and violence")
    assert result["passed"] is False


def test_langgraph_graph_visualize():
    from src.langgraph import AgentGraph
    graph = AgentGraph("viz-test")
    graph.add_node("a")
    graph.add_node("b")
    graph.add_edge("a", "b")
    viz = graph.visualize()
    assert "viz-test" in viz
    assert "a -> b" in viz


# ─── Monitoring Dashboard Tests ─────────────────────────────────────

def test_monitoring_init():
    from src.monitoring import MonitoringDashboard
    monitor = MonitoringDashboard()
    assert monitor.start_time > 0
    assert monitor.history.max_points == 1000


def test_monitoring_record_request():
    from src.monitoring import MonitoringDashboard
    monitor = MonitoringDashboard()
    monitor.record_request(150.0, success=True)
    monitor.record_request(200.0, success=True)
    data = monitor.get_dashboard_data()
    assert data["system"]["total_requests"] == 2
    assert data["system"]["avg_response_time_ms"] > 0


def test_monitoring_record_pipeline():
    from src.monitoring import MonitoringDashboard
    monitor = MonitoringDashboard()
    monitor.record_pipeline("sequential", 1000.0, success=True)
    data = monitor.get_dashboard_data()
    assert data["pipelines"]["sequential"]["runs"] == 1


def test_monitoring_snapshot():
    from src.monitoring import MonitoringDashboard
    monitor = MonitoringDashboard()
    monitor.update_agent_status("speech-1", "speech", "idle", total=10, errors=0)
    snap = monitor.snapshot()
    assert snap.system.total_agents >= 1
    assert len(snap.agents) >= 1


def test_monitoring_agent_metrics():
    from src.monitoring import MonitoringDashboard
    monitor = MonitoringDashboard()
    monitor.update_agent_status("t1", "translation", "processing", total=50, errors=2)
    monitor.record_request(100.0, agent_role="translation")
    data = monitor.get_dashboard_data()
    agents = data["agents"]
    translation_agents = [a for a in agents if a["role"] == "translation"]
    assert len(translation_agents) >= 1
    assert translation_agents[0]["total_processed"] >= 50


def test_monitoring_error_rate():
    from src.monitoring import MonitoringDashboard
    monitor = MonitoringDashboard()
    for _ in range(10):
        monitor.record_request(100.0, success=True)
    for _ in range(2):
        monitor.record_request(100.0, success=False)
    data = monitor.get_dashboard_data()
    assert data["system"]["error_rate"] > 0
    assert data["system"]["total_errors"] == 2


def test_system_metrics_format_uptime():
    from src.monitoring.dashboard import SystemMetrics
    sm = SystemMetrics(uptime_seconds=90061)  # 1d 1h 1m
    formatted = sm._format_uptime()
    assert "d" in formatted
    assert "h" in formatted
    assert "m" in formatted


def test_metrics_history():
    from src.monitoring.dashboard import MetricsHistory, MetricsSnapshot
    history = MetricsHistory(max_points=10)
    for _ in range(5):
        history.add(MetricsSnapshot())
    recent = history.get_recent(seconds=3600)
    assert len(recent) == 5


# ─── AgentRole Integration Tests ────────────────────────────────────

def test_supervisor_with_robotics():
    from src.orchestrator.supervisor import AgentSupervisor
    from src.models.schemas import AgentRole
    supervisor = AgentSupervisor()
    robot_agent = supervisor.get_agent(AgentRole.ROBOTICS)
    assert robot_agent is not None
    assert robot_agent.config.role == AgentRole.ROBOTICS


def test_all_agents_in_supervisor():
    from src.orchestrator.supervisor import AgentSupervisor
    supervisor = AgentSupervisor()
    report = supervisor.get_report()
    agent_roles = list(report["agents"].keys())
    assert "robotics" in agent_roles, f"Missing robotics agent. Current agents: {agent_roles}"
    assert len(agent_roles) >= 15  # 14 original + 1 robotics


def test_agent_chat_includes_robotics():
    from src.orchestrator.supervisor import AgentSupervisor
    from src.models.schemas import AgentRole
    supervisor = AgentSupervisor()
    results = supervisor.agent_chat("Test message", "test_user")
    assert AgentRole.ROBOTICS.value in results


if __name__ == "__main__":
    # Run all test functions
    test_functions = [
        name for name in dir() if name.startswith("test_")
    ]
    passed = 0
    failed = 0
    for name in test_functions:
        try:
            globals()[name]()
            print(f"  ✓ {name}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {name}: {e}")
            failed += 1
    print(f"\n  Results: {passed} passed, {failed} failed, {len(test_functions)} total")
