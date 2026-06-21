import time
import json
import uuid
import logging
import threading
from dataclasses import dataclass, field
from typing import Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class MetricsCollector:
    def __init__(self):
        self._lock = threading.Lock()
        self._counters: dict[str, int] = defaultdict(int)
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = defaultdict(list)
        self._timers: dict[str, list[float]] = defaultdict(list)

    def increment(self, metric: str, value: int = 1):
        with self._lock:
            self._counters[metric] += value

    def gauge(self, metric: str, value: float):
        with self._lock:
            self._gauges[metric] = value

    def observe(self, metric: str, value: float):
        with self._lock:
            self._histograms[metric].append(value)
            if len(self._histograms[metric]) > 1000:
                self._histograms[metric] = self._histograms[metric][-1000:]

    def time(self, metric: str, duration_ms: float):
        with self._lock:
            self._timers[metric].append(duration_ms)
            if len(self._timers[metric]) > 1000:
                self._timers[metric] = self._timers[metric][-1000:]

    def snapshot(self) -> dict:
        with self._lock:
            hist_summary = {}
            for k, v in self._histograms.items():
                if v:
                    hist_summary[k] = {"count": len(v), "min": min(v), "max": max(v), "avg": sum(v) / len(v)}
            timer_summary = {}
            for k, v in self._timers.items():
                if v:
                    timer_summary[k] = {"count": len(v), "min": min(v), "max": max(v), "avg": sum(v) / len(v)}
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": hist_summary,
                "timers": timer_summary,
            }

    def reset(self):
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            self._timers.clear()


metrics = MetricsCollector()


class StructuredLogger:
    def __init__(self, service: str = "universal-ai", level: str = "INFO"):
        self.service = service
        self.level = level.upper()

    def log(self, level: str, message: str, **kwargs):
        entry = {
            "timestamp": time.time(),
            "level": level.upper(),
            "service": self.service,
            "message": message,
            "trace_id": kwargs.pop("trace_id", ""),
            "span_id": kwargs.pop("span_id", ""),
        }
        entry.update(kwargs)
        log_fn = getattr(logger, level.lower(), logger.info)
        log_fn(json.dumps(entry))
        metrics.increment(f"log.{level.lower()}")

    def info(self, message: str, **kwargs):
        self.log("INFO", message, **kwargs)

    def warn(self, message: str, **kwargs):
        self.log("WARN", message, **kwargs)

    def error(self, message: str, **kwargs):
        self.log("ERROR", message, **kwargs)

    def debug(self, message: str, **kwargs):
        if self.level == "DEBUG":
            self.log("DEBUG", message, **kwargs)


@dataclass
class HealthProbe:
    service_name: str = "universal-ai"
    status: str = "healthy"
    checks: dict = field(default_factory=dict)
    version: str = "2.0.0"
    uptime: float = field(default_factory=time.time)

    def check(self, component: str, healthy: bool, detail: str = ""):
        self.checks[component] = {"healthy": healthy, "detail": detail, "checked_at": time.time()}
        if not healthy:
            self.status = "degraded"

    def report(self) -> dict:
        return {
            "service": self.service_name,
            "status": self.status,
            "version": self.version,
            "uptime_seconds": int(time.time() - self.uptime),
            "checks": self.checks,
            "timestamp": time.time(),
        }

    def is_healthy(self) -> bool:
        return self.status == "healthy" and all(c["healthy"] for c in self.checks.values())


class TracingContext:
    def __init__(self):
        self._local = threading.local()

    @property
    def trace_id(self) -> str:
        if not hasattr(self._local, "trace_id"):
            self._local.trace_id = uuid.uuid4().hex[:16]
        return self._local.trace_id

    @trace_id.setter
    def trace_id(self, value: str):
        self._local.trace_id = value

    @property
    def span_id(self) -> str:
        if not hasattr(self._local, "span_id"):
            self._local.span_id = uuid.uuid4().hex[:12]
        return self._local.span_id

    def new_span(self):
        self._local.span_id = uuid.uuid4().hex[:12]

    def get_status(self) -> dict:
        return {"trace_id": self.trace_id, "span_id": self.span_id}
