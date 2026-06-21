import time
import uuid
import threading
import logging
from dataclasses import dataclass, field
from typing import Optional, Any
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CachePolicy:
    LRU = "lru"
    TTL = "ttl"
    FIFO = "fifo"
    LFU = "lfu"


@dataclass
class CacheStats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    size: int = 0
    max_size: int = 1000

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / max(total, 1)

    def summary(self) -> dict:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(self.hit_rate, 4),
            "evictions": self.evictions,
            "size": self.size,
            "max_size": self.max_size,
        }


class CacheLayer:
    def __init__(self, name: str = "default", max_size: int = 1000, ttl_seconds: int = 300, policy: str = CachePolicy.LRU):
        self.name = name
        self.max_size = max_size
        self.ttl = ttl_seconds
        self.policy = policy
        self._store: dict[str, Any] = {}
        self._ttl: dict[str, float] = {}
        self._access: OrderedDict = OrderedDict()
        self._freq: dict[str, int] = {}
        self._lock = threading.Lock()
        self.stats = CacheStats(max_size=max_size)

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key in self._store:
                if time.time() > self._ttl.get(key, float("inf")):
                    self._evict_key(key)
                    self.stats.misses += 1
                    return None
                self._access.move_to_end(key)
                self._freq[key] = self._freq.get(key, 0) + 1
                self.stats.hits += 1
                return self._store[key]
            self.stats.misses += 1
            return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        with self._lock:
            if len(self._store) >= self.max_size and key not in self._store:
                self._evict()
            self._store[key] = value
            self._ttl[key] = time.time() + (ttl or self.ttl)
            self._access[key] = time.time()
            self._freq[key] = self._freq.get(key, 0) + 1
            self.stats.size = len(self._store)

    def delete(self, key: str):
        with self._lock:
            self._evict_key(key)

    def clear(self):
        with self._lock:
            self._store.clear()
            self._ttl.clear()
            self._access.clear()
            self._freq.clear()
            self.stats = CacheStats(max_size=self.max_size)

    def _evict(self):
        if not self._store:
            return
        if self.policy == CachePolicy.LRU:
            key, _ = self._access.popitem(last=False)
        elif self.policy == CachePolicy.LFU:
            key = min(self._freq, key=lambda k: self._freq[k])
            del self._freq[key]
            self._access.pop(key, None)
        else:
            key, _ = self._access.popitem(last=False)
        self._evict_key(key, count=True)

    def _evict_key(self, key: str, count: bool = False):
        self._store.pop(key, None)
        self._ttl.pop(key, None)
        self._access.pop(key, None)
        self._freq.pop(key, None)
        if count:
            self.stats.evictions += 1
        self.stats.size = len(self._store)

    def get_status(self) -> dict:
        return self.stats.summary()


class DistributedCache:
    def __init__(self):
        self.layers: dict[str, CacheLayer] = {}
        self._lock = threading.Lock()

    def add_layer(self, name: str, max_size: int = 1000, ttl: int = 300, policy: str = CachePolicy.LRU) -> CacheLayer:
        layer = CacheLayer(name=name, max_size=max_size, ttl_seconds=ttl, policy=policy)
        with self._lock:
            self.layers[name] = layer
        return layer

    def get(self, key: str, layer: str = "default") -> Optional[Any]:
        cl = self.layers.get(layer)
        if cl:
            value = cl.get(key)
            if value is not None:
                return value
        for other in self.layers.values():
            if other.name != layer:
                value = other.get(key)
                if value is not None:
                    return value
        return None

    def set(self, key: str, value: Any, layer: str = "default", ttl: Optional[int] = None):
        cl = self.layers.get(layer)
        if cl:
            cl.set(key, value, ttl)

    def get_status(self) -> dict:
        return {name: layer.get_status() for name, layer in self.layers.items()}
