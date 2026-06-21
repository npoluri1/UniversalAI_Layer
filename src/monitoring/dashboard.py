"""
Monitoring Dashboard — Real-time system monitoring, metrics visualization,
agent status tracking, performance graphs, and health dashboards.
"""

import time
import json
import logging
import threading
from dataclasses import dataclass, field
from typing import Optional
from collections import deque, defaultdict

logger = logging.getLogger(__name__)


@dataclass
class SystemMetrics:
    """Overall system performance metrics."""
    uptime_seconds: float = 0.0
    total_requests: int = 0
    active_agents: int = 0
    total_agents: int = 0
    avg_response_time_ms: float = 0.0
    p95_response_time_ms: float = 0.0
    p99_response_time_ms: float = 0.0
    error_rate: float = 0.0
    total_errors: int = 0
    cache_hit_rate: float = 0.0
    memory_usage_mb: float = 0.0
    cpu_usage_pct: float = 0.0
    active_pipelines: int = 0
    translations_completed: int = 0
    languages_served: int = 0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {
            "uptime_seconds": int(self.uptime_seconds),
            "uptime_formatted": self._format_uptime(),
            "total_requests": self.total_requests,
            "active_agents": self.active_agents,
            "total_agents": self.total_agents,
            "avg_response_time_ms": round(self.avg_response_time_ms, 2),
            "p95_response_time_ms": round(self.p95_response_time_ms, 2),
            "p99_response_time_ms": round(self.p99_response_time_ms, 2),
            "error_rate": round(self.error_rate * 100, 2),
            "total_errors": self.total_errors,
            "cache_hit_rate": round(self.cache_hit_rate * 100, 2),
            "memory_usage_mb": round(self.memory_usage_mb, 1),
            "cpu_usage_pct": round(self.cpu_usage_pct, 1),
            "active_pipelines": self.active_pipelines,
            "translations_completed": self.translations_completed,
            "languages_served": self.languages_served,
        }

    def _format_uptime(self) -> str:
        days = int(self.uptime_seconds // 86400)
        hours = int((self.uptime_seconds % 86400) // 3600)
        minutes = int((self.uptime_seconds % 3600) // 60)
        parts = []
        if days > 0:
            parts.append(f"{days}d")
        if hours > 0:
            parts.append(f"{hours}h")
        parts.append(f"{minutes}m")
        return " ".join(parts)


@dataclass
class AgentMetrics:
    """Per-agent performance metrics."""
    agent_id: str = ""
    role: str = ""
    status: str = "idle"
    total_processed: int = 0
    error_count: int = 0
    avg_processing_time_ms: float = 0.0
    uptime_seconds: float = 0.0
    last_active: float = 0.0
    memory_mb: float = 0.0

    def to_dict(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "role": self.role,
            "status": self.status,
            "total_processed": self.total_processed,
            "error_count": self.error_count,
            "error_rate": round(self.error_count / max(self.total_processed, 1) * 100, 2),
            "avg_processing_time_ms": round(self.avg_processing_time_ms, 2),
            "uptime_seconds": int(self.uptime_seconds),
            "last_active": self.last_active,
            "memory_mb": round(self.memory_mb, 1),
        }


@dataclass
class MetricsSnapshot:
    """A time-stamped snapshot of system metrics for time-series analysis."""
    timestamp: float = field(default_factory=time.time)
    system: SystemMetrics = field(default_factory=SystemMetrics)
    agents: list = field(default_factory=list)
    pipelines: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "datetime": time.ctime(self.timestamp),
            "system": self.system.to_dict(),
            "agents": [a.to_dict() if isinstance(a, AgentMetrics) else a for a in self.agents],
            "pipelines": self.pipelines,
        }


class MetricsHistory:
    """Time-series storage for metrics with rolling window."""

    def __init__(self, max_points: int = 1000):
        self.max_points = max_points
        self.points: deque = deque(maxlen=max_points)
        self._lock = threading.Lock()

    def add(self, snapshot: MetricsSnapshot):
        with self._lock:
            self.points.append(snapshot)

    def get_recent(self, seconds: int = 300) -> list:
        """Get metrics from the last N seconds."""
        cutoff = time.time() - seconds
        with self._lock:
            return [p for p in self.points if p.timestamp >= cutoff]

    def get_time_series(self, metric: str = "avg_response_time_ms", limit: int = 100) -> list[dict]:
        """Get time-series data for a specific metric."""
        with self._lock:
            recent = list(self.points)[-limit:]
            return [
                {
                    "timestamp": p.timestamp,
                    "time": time.ctime(p.timestamp),
                    "value": getattr(p.system, metric, 0),
                }
                for p in recent
            ]

    def get_agent_time_series(self, agent_role: str, metric: str = "avg_processing_time_ms", limit: int = 100) -> list[dict]:
        """Get time-series data for a specific agent/metric."""
        with self._lock:
            recent = list(self.points)[-limit:]
            series = []
            for p in recent:
                for agent in p.agents:
                    if isinstance(agent, AgentMetrics) and agent.role == agent_role:
                        series.append({
                            "timestamp": p.timestamp,
                            "time": time.ctime(p.timestamp),
                            "value": getattr(agent, metric, 0),
                        })
            return series

    def clear(self):
        with self._lock:
            self.points.clear()


class MonitoringDashboard:
    """Real-time monitoring dashboard aggregating system, agent, and pipeline metrics."""

    def __init__(self):
        self.start_time = time.time()
        self.history = MetricsHistory(max_points=1000)
        self._lock = threading.Lock()
        self._system_metrics = SystemMetrics()
        self._agent_metrics: dict[str, AgentMetrics] = {}
        self._pipeline_metrics: dict = defaultdict(lambda: {"runs": 0, "avg_duration_ms": 0.0, "successes": 0, "failures": 0})

    def record_request(self, duration_ms: float, success: bool = True, agent_role: str = ""):
        """Record a request/operation."""
        with self._lock:
            self._system_metrics.total_requests += 1
            if not success:
                self._system_metrics.total_errors += 1

            n = self._system_metrics.total_requests
            self._system_metrics.avg_response_time_ms = (
                (self._system_metrics.avg_response_time_ms * (n - 1) + duration_ms) / n
            )

            if agent_role:
                self._update_agent_metrics(agent_role, duration_ms, success)

    def record_pipeline(self, pipeline_type: str, duration_ms: float, success: bool = True):
        """Record pipeline execution metrics."""
        with self._lock:
            pm = self._pipeline_metrics[pipeline_type]
            pm["runs"] += 1
            pm["avg_duration_ms"] = (pm["avg_duration_ms"] * (pm["runs"] - 1) + duration_ms) / pm["runs"]
            if success:
                pm["successes"] += 1
            else:
                pm["failures"] += 1
            self._system_metrics.translations_completed += 1

    def update_agent_status(self, agent_id: str, role: str, status: str,
                            total: int = 0, errors: int = 0):
        """Update status for a specific agent."""
        with self._lock:
            if agent_id not in self._agent_metrics:
                self._agent_metrics[agent_id] = AgentMetrics(agent_id=agent_id, role=role)
            am = self._agent_metrics[agent_id]
            am.status = status
            am.total_processed = total
            am.error_count = errors
            am.last_active = time.time()

    def _update_agent_metrics(self, role: str, duration_ms: float, success: bool):
        for am in self._agent_metrics.values():
            if am.role == role:
                am.total_processed += 1
                n = am.total_processed
                am.avg_processing_time_ms = (am.avg_processing_time_ms * (n - 1) + duration_ms) / n
                if not success:
                    am.error_count += 1

    def snapshot(self) -> MetricsSnapshot:
        """Take a snapshot of current metrics."""
        with self._lock:
            elapsed = time.time() - self.start_time
            self._system_metrics.uptime_seconds = elapsed
            self._system_metrics.active_agents = sum(
                1 for am in self._agent_metrics.values() if am.status == "processing"
            )
            self._system_metrics.total_agents = len(self._agent_metrics)
            self._system_metrics.error_rate = (
                self._system_metrics.total_errors / max(self._system_metrics.total_requests, 1)
            )
            self._system_metrics.timestamp = time.time()
            self._system_metrics.active_pipelines = sum(
                1 for pm in self._pipeline_metrics.values() if pm["runs"] > 0
            )
            self._system_metrics.languages_served = 25

            snapshot = MetricsSnapshot(
                timestamp=time.time(),
                system=self._system_metrics,
                agents=[am.to_dict() for am in self._agent_metrics.values()],
                pipelines=dict(self._pipeline_metrics),
            )
            self.history.add(snapshot)
            return snapshot

    def get_dashboard_data(self) -> dict:
        """Get complete dashboard data for the web UI."""
        snapshot = self.snapshot()
        recent_requests = self.history.get_time_series("avg_response_time_ms", 50)

        return {
            "system": snapshot.system.to_dict(),
            "agents": [am.to_dict() for am in self._agent_metrics.values()],
            "pipelines": dict(self._pipeline_metrics),
            "recent_requests": recent_requests,
            "history_points": len(self.history.points),
        }

    def get_status(self) -> dict:
        return {
            "uptime": int(time.time() - self.start_time),
            "total_requests": self._system_metrics.total_requests,
            "total_errors": self._system_metrics.total_errors,
            "agent_count": len(self._agent_metrics),
        }
