import time
import random
import threading
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Callable

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreaker:
    name: str = "default"
    failure_threshold: int = 5
    recovery_timeout: float = 30.0
    half_open_max_calls: int = 3
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: float = 0.0
    half_open_calls: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def call(self, fn: Callable, *args, **kwargs) -> Any:
        with self._lock:
            if self.state == CircuitState.OPEN:
                if time.time() - self.last_failure_time > self.recovery_timeout:
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_calls = 0
                else:
                    raise Exception(f"Circuit breaker {self.name} is OPEN")

        try:
            result = fn(*args, **kwargs)
            with self._lock:
                self._on_success()
            return result
        except Exception:
            with self._lock:
                self._on_failure()
            raise

    def _on_success(self):
        if self.state == CircuitState.HALF_OPEN:
            self.half_open_calls += 1
            if self.half_open_calls >= self.half_open_max_calls:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.half_open_calls = 0
        elif self.state == CircuitState.CLOSED:
            self.failure_count = 0

    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.OPEN
        elif self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN

    def reset(self):
        with self._lock:
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.half_open_calls = 0

    def get_status(self) -> dict:
        return {"name": self.name, "state": self.state.value, "failure_count": self.failure_count, "last_failure": time.ctime(self.last_failure_time) if self.last_failure_time else None}


@dataclass
class RetryPolicy:
    max_retries: int = 3
    base_delay: float = 0.1
    max_delay: float = 5.0
    backoff_factor: float = 2.0
    jitter: bool = True
    retry_on: tuple = (Exception,)

    def execute(self, fn: Callable, *args, **kwargs) -> Any:
        last_exception = None
        for attempt in range(self.max_retries + 1):
            try:
                return fn(*args, **kwargs)
            except self.retry_on as e:
                last_exception = e
                if attempt < self.max_retries:
                    delay = min(self.base_delay * (self.backoff_factor ** attempt), self.max_delay)
                    if self.jitter:
                        delay *= 1 + random.random() * 0.5
                    logger.info(f"Retry {attempt+1}/{self.max_retries} after {delay:.2f}s: {e}")
                    time.sleep(delay)
        raise last_exception


class RateLimiter:
    def __init__(self, max_calls: int = 60, window_seconds: float = 60.0):
        self.max_calls = max_calls
        self.window = window_seconds
        self._calls: list[float] = []
        self._lock = threading.Lock()

    def acquire(self) -> bool:
        with self._lock:
            now = time.time()
            self._calls = [t for t in self._calls if now - t < self.window]
            if len(self._calls) < self.max_calls:
                self._calls.append(now)
                return True
            return False

    def wait_and_acquire(self, timeout: float = 30.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.acquire():
                return True
            time.sleep(0.1)
        return False

    def remaining(self) -> int:
        with self._lock:
            now = time.time()
            self._calls = [t for t in self._calls if now - t < self.window]
            return max(0, self.max_calls - len(self._calls))

    def get_status(self) -> dict:
        return {"max_calls": self.max_calls, "window_s": self.window, "remaining": self.remaining()}


class Bulkhead:
    def __init__(self, max_concurrent: int = 10, max_queue: int = 20):
        self.max_concurrent = max_concurrent
        self.max_queue = max_queue
        self._semaphore = threading.Semaphore(max_concurrent)
        self._current = 0
        self._queued = 0
        self._lock = threading.Lock()
        self._rejected = 0

    def execute(self, fn: Callable, *args, **kwargs) -> Any:
        with self._lock:
            if self._current >= self.max_concurrent:
                if self._queued >= self.max_queue:
                    self._rejected += 1
                    raise Exception("Bulkhead queue full")
                self._queued += 1
        try:
            self._semaphore.acquire()
            with self._lock:
                self._current += 1
                self._queued -= 1 if self._queued > 0 else 0
            return fn(*args, **kwargs)
        finally:
            self._semaphore.release()
            with self._lock:
                self._current -= 1

    def get_status(self) -> dict:
        return {"max_concurrent": self.max_concurrent, "current": self._current, "queued": self._queued, "rejected": self._rejected}


class ResiliencePipeline:
    def __init__(self, name: str = "pipeline"):
        self.name = name
        self.circuit_breaker = CircuitBreaker(name=name)
        self.retry = RetryPolicy(max_retries=3)
        self.rate_limiter = RateLimiter(max_calls=100)
        self.bulkhead = Bulkhead(max_concurrent=20)

    def execute(self, fn: Callable, *args, **kwargs) -> Any:
        if not self.rate_limiter.acquire():
            raise Exception("Rate limit exceeded")
        return self.bulkhead.execute(lambda: self.retry.execute(lambda: self.circuit_breaker.call(fn, *args, **kwargs)))

    def get_status(self) -> dict:
        return {
            "circuit_breaker": self.circuit_breaker.get_status(),
            "retry": {"max_retries": self.retry.max_retries},
            "rate_limiter": self.rate_limiter.get_status(),
            "bulkhead": self.bulkhead.get_status(),
        }
