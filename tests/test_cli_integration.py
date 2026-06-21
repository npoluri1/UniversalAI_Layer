"""
Integration tests for new CLI modes: rag, mcp, video, langgraph.
Tests that all modes execute successfully end-to-end.
"""

import sys
import os
import subprocess
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _run_cli(mode: str, *args: str) -> subprocess.CompletedProcess:
    """Run main.py with the given mode and return the result."""
    cmd = [sys.executable, str(PROJECT_ROOT / "main.py"), "--mode", mode, *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(PROJECT_ROOT),
    )


class TestRAGMode:
    """Test the RAG CLI mode end-to-end."""

    def test_rag_mode_runs(self):
        result = _run_cli("rag")
        assert result.returncode == 0, f"RAG mode failed:\n{result.stderr}"
        assert "RAG" in result.stdout or "Vector" in result.stdout or "Search" in result.stdout
        assert "dimension" in result.stdout.lower() or "chunk" in result.stdout.lower()

    def test_rag_mode_creates_embeddings(self):
        result = _run_cli("rag")
        assert "documents" in result.stdout.lower() or "chunks" in result.stdout.lower()
        assert "embedding" in result.stdout.lower()


class TestMCPMode:
    """Test the MCP CLI mode end-to-end."""

    def test_mcp_mode_runs(self):
        result = _run_cli("mcp")
        assert result.returncode == 0, f"MCP mode failed:\n{result.stderr}"
        assert "MCP" in result.stdout or "tools" in result.stdout.lower()

    def test_mcp_registers_tools(self):
        result = _run_cli("mcp")
        assert "12 tools" in result.stdout.lower() or "translate" in result.stdout.lower()

    def test_mcp_translates(self):
        result = _run_cli("mcp")
        assert "Hello world" in result.stdout
        assert "confidence" in result.stdout.lower()


class TestVideoMode:
    """Test the Video CLI mode end-to-end."""

    def test_video_mode_runs(self):
        result = _run_cli("video")
        assert result.returncode == 0, f"Video mode failed:\n{result.stderr}"
        assert "Scene" in result.stdout or "video" in result.stdout.lower()

    def test_video_detects_scenes(self):
        result = _run_cli("video")
        assert "scenes" in result.stdout.lower() or "detected" in result.stdout.lower()

    def test_video_codec_analysis(self):
        result = _run_cli("video")
        assert "H.264" in result.stdout or "codec" in result.stdout.lower() or "H.265" in result.stdout


class TestLangGraphMode:
    """Test the LangGraph CLI mode end-to-end."""

    def test_langgraph_mode_runs(self):
        result = _run_cli("langgraph")
        assert result.returncode == 0, f"LangGraph mode failed:\n{result.stderr}"
        assert "LangGraph" in result.stdout or "Chain" in result.stdout or "translation" in result.stdout.lower()

    def test_langgraph_translation_chain(self):
        result = _run_cli("langgraph")
        assert "confidence" in result.stdout.lower() or "quality" in result.stdout.lower()

    def test_langgraph_analysis_chain(self):
        result = _run_cli("langgraph")
        assert "sentiment" in result.stdout.lower() or "analysis" in result.stdout.lower()

    def test_langgraph_moderation_chain(self):
        result = _run_cli("langgraph")
        assert "allow" in result.stdout.lower() or "moderation" in result.stdout.lower()


class TestWebServerMode:
    """Test the web server starts and serves endpoints."""

    def test_web_server_health(self):
        """Quick smoke test - server imports and seeding works."""
        # Import the server module (triggers monitoring seed)
        from src.web.server import run_web_server, MONITOR

        # Verify module imported and monitoring has seeded agents
        assert callable(run_web_server)
        data = MONITOR.get_dashboard_data()
        assert len(data["agents"]) > 0, "Monitoring should have seeded agents"

    def test_dashboard_html_exists(self):
        """Verify the dashboard HTML file is present."""
        dpath = PROJECT_ROOT / "src" / "web" / "dashboard.html"
        assert dpath.exists(), f"Dashboard HTML not found at {dpath}"
        content = dpath.read_text(encoding="utf-8")
        assert "UniversalAI Layer" in content
        assert "monitor" in content.lower()


class TestAllModes:
    """Test the 'all' meta-mode."""

    def test_all_modes_integration(self):
        """Quick run of --mode all (capped to prevent long execution)."""
        result = _run_cli("all")
        assert result.returncode == 0, f"All modes failed:\n{result.stderr}"
        assert "agents" in result.stdout.lower() or "initialized" in result.stdout.lower()
