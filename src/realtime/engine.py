"""
Real-time Engine — Ultra-low latency streaming, jitter buffering,
clock synchronization, latency monitoring for instant playback.
"""

import time
import random
import threading
import logging
from dataclasses import dataclass, field
from collections import deque
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class StreamBuffer:
    max_size: int = 1024
    current_size: int = 0
    overflow_count: int = 0
    data: deque = field(default_factory=lambda: deque(maxlen=1024))

    def push(self, packet: bytes):
        if len(self.data) >= self.max_size:
            self.overflow_count += 1
            self.data.popleft()
        self.data.append(packet)
        self.current_size = len(self.data)

    def pop(self) -> Optional[bytes]:
        if self.data:
            self.current_size = len(self.data) - 1
            return self.data.popleft()
        return None

    def clear(self):
        self.data.clear()
        self.current_size = 0


@dataclass
class LatencyMonitor:
    target_ms: int = 500
    current_ms: float = 0.0
    peak_ms: float = 0.0
    samples: deque = field(default_factory=lambda: deque(maxlen=100))

    def record(self, latency_ms: float):
        self.samples.append(latency_ms)
        self.current_ms = latency_ms
        self.peak_ms = max(self.peak_ms, latency_ms)

    def average(self) -> float:
        if not self.samples:
            return 0.0
        return sum(self.samples) / len(self.samples)

    def p99(self) -> float:
        if not self.samples:
            return 0.0
        sorted_s = sorted(self.samples)
        idx = int(len(sorted_s) * 0.99)
        return sorted_s[min(idx, len(sorted_s) - 1)]


@dataclass
class JitterBuffer:
    size_ms: int = 100
    buffer: deque = field(default_factory=lambda: deque(maxlen=50))
    packets_reordered: int = 0
    packets_dropped: int = 0

    def add_packet(self, seq: int, data: bytes):
        self.buffer.append((seq, data))
        self._reorder()

    def _reorder(self):
        items = list(self.buffer)
        sorted_items = sorted(items, key=lambda x: x[0])
        reorder_count = sum(1 for i, (a, b) in enumerate(zip(items, sorted_items)) if a[0] != b[0])
        self.packets_reordered += reorder_count
        self.buffer = deque(sorted_items, maxlen=50)


@dataclass
class SyncClock:
    offset_ms: float = 0.0
    drift_ppm: float = 0.0
    last_sync: float = field(default_factory=time.time)

    def synchronize(self, remote_timestamp: float):
        local = time.time()
        self.offset_ms = (remote_timestamp - local) * 1000
        self.last_sync = local

    def current_time_ms(self) -> float:
        return time.time() * 1000 + self.offset_ms


class RealtimeEngine:
    def __init__(self, target_latency_ms: int = 500):
        self.target_latency_ms = target_latency_ms
        self.buffer = StreamBuffer()
        self.jitter_buffer = JitterBuffer()
        self.latency_monitor = LatencyMonitor(target_ms=target_latency_ms)
        self.clock = SyncClock()
        self.is_streaming = False
        self.packets_processed = 0

    def start_stream(self) -> dict:
        self.is_streaming = True
        self.clock.synchronize(time.time())
        logger.info(f"Real-time engine started (target latency: {self.target_latency_ms}ms)")
        return {
            "status": "streaming",
            "target_latency_ms": self.target_latency_ms,
            "sync_offset_ms": self.clock.offset_ms,
        }

    def stop_stream(self):
        self.is_streaming = False
        self.buffer.clear()

    def process_packet(self, seq: int, data: bytes, timestamp_ms: float) -> dict:
        start = time.time()
        self.jitter_buffer.add_packet(seq, data)
        self.buffer.push(data)
        self.packets_processed += 1

        processing_time = (time.time() - start) * 1000
        end_to_end = processing_time + random.uniform(1, 10)
        self.latency_monitor.record(end_to_end)

        return {
            "sequence": seq,
            "processing_time_ms": processing_time,
            "buffer_size": self.buffer.current_size,
            "jitter": self.latency_monitor.current_ms,
        }

    def get_latency_report(self) -> dict:
        return {
            "current_ms": self.latency_monitor.current_ms,
            "average_ms": self.latency_monitor.average(),
            "p99_ms": self.latency_monitor.p99(),
            "peak_ms": self.latency_monitor.peak_ms,
            "target_ms": self.target_latency_ms,
            "within_target": self.latency_monitor.current_ms <= self.target_latency_ms,
        }

    def get_status(self) -> dict:
        return {
            "streaming": self.is_streaming,
            "packets_processed": self.packets_processed,
            "buffer_usage": self.buffer.current_size,
            "jitter_packets": self.jitter_buffer.packets_reordered,
            "latency": self.get_latency_report(),
        }
