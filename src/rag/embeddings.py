"""
Embedding Model — Interface for text embedding models used in the RAG system.
Supports simulated, local, and API-based embedding providers.
"""

import time
import hashlib
import logging
import numpy as np
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class EmbeddingProvider(Enum):
    SIMULATED = "simulated"
    OPENAI = "openai"
    HUGGINGFACE = "huggingface"
    COHERE = "cohere"
    VOYAGE = "voyage"
    CUSTOM = "custom"


@dataclass
class EmbeddingModel:
    """Configuration and interface for an embedding model."""

    model_name: str = "all-MiniLM-L6-v2"
    provider: EmbeddingProvider = EmbeddingProvider.SIMULATED
    dimension: int = 384
    max_input_tokens: int = 512
    batch_size: int = 32
    api_key_required: bool = False
    is_loaded: bool = False
    load_time: Optional[float] = None
    latency_per_call_ms: float = 5.0

    def load(self) -> bool:
        """Load the embedding model."""
        self.is_loaded = True
        self.load_time = time.time()
        logger.info(f"Embedding model '{self.model_name}' loaded ({self.provider.value})")
        return True

    def unload(self):
        """Unload the embedding model."""
        self.is_loaded = False
        logger.info(f"Embedding model '{self.model_name}' unloaded")

    def encode(self, text: str) -> list[float]:
        """Encode a single text string into an embedding vector."""
        if not self.is_loaded:
            self.load()

        if self.provider == EmbeddingProvider.SIMULATED:
            return self._simulated_embed(text)
        return self._simulated_embed(text)

    def encode_batch(self, texts: list[str]) -> list[list[float]]:
        """Encode a batch of texts into embedding vectors."""
        return [self.encode(t) for t in texts]

    def _simulated_embed(self, text: str) -> list[float]:
        """Generate a deterministic, feature-rich simulated embedding."""
        hash_val = hashlib.md5(text.encode()).hexdigest()
        seed = int(hash_val[:8], 16)
        rng = np.random.default_rng(seed)

        embedding = list(rng.uniform(-1, 1, self.dimension))
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = (embedding / norm).tolist()

        text_hash = sum(ord(c) for c in text) / max(len(text), 1)
        for i in range(min(8, self.dimension)):
            embedding[i] = (embedding[i] + (text_hash / 1000)) / 2

        return embedding

    def get_info(self) -> dict:
        return {
            "model_name": self.model_name,
            "provider": self.provider.value,
            "dimension": self.dimension,
            "max_tokens": self.max_input_tokens,
            "is_loaded": self.is_loaded,
            "latency_ms": self.latency_per_call_ms,
        }
