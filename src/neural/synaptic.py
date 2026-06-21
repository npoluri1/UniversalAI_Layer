"""
Neural Processing — Synaptic pathway simulation, neural pattern
recognition, brain plasticity, thought embeddings.
"""

import time
import random
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class SynapticPathway:
    source_region: str = ""
    target_region: str = ""
    strength: float = 0.5
    latency_ms: float = 2.0
    plasticity: float = 0.1
    activation_count: int = 0

    def strengthen(self, amount: float = 0.05):
        self.strength = min(1.0, self.strength + amount)
        self.plasticity = max(0.01, self.plasticity - amount * 0.1)

    def transmit(self, signal: float) -> float:
        self.activation_count += 1
        return signal * self.strength * (1 - self.latency_ms / 100)


@dataclass
class NeuralPattern:
    pattern_id: str = field(default_factory=lambda: f"np-{int(time.time())}")
    neurons_involved: list = field(default_factory=list)
    frequency: float = 10.0
    coherence: float = 0.5
    is_learned: bool = False
    timestamp: float = field(default_factory=time.time)


@dataclass
class ThoughtEmbedding:
    text: str = ""
    vector: list = field(default_factory=list)
    emotional_valence: float = 0.5
    semantic_density: float = 0.5
    novelty: float = 0.3


class BrainPlasticityModel:
    """Simulates Hebbian learning and neuroplasticity."""

    def __init__(self, learning_rate: float = 0.01):
        self.learning_rate = learning_rate
        self.synaptic_matrix = {}
        self.patterns_learned = 0

    def learn_pattern(self, pattern: NeuralPattern):
        pattern.is_learned = True
        self.patterns_learned += 1
        key = f"{pattern.pattern_id}"
        self.synaptic_matrix[key] = {
            "pattern": pattern,
            "strength": min(1.0, 0.3 + self.learning_rate * self.patterns_learned),
            "last_activated": time.time(),
        }

    def recall(self, cue: str) -> Optional[NeuralPattern]:
        for key, data in self.synaptic_matrix.items():
            if cue.lower() in key.lower():
                data["strength"] = min(1.0, data["strength"] + 0.05)
                return data["pattern"]
        return None

    def get_plasticity_status(self) -> dict:
        return {
            "patterns_learned": self.patterns_learned,
            "synaptic_connections": len(self.synaptic_matrix),
            "learning_rate": self.learning_rate,
            "avg_strength": sum(d["strength"] for d in self.synaptic_matrix.values()) / max(len(self.synaptic_matrix), 1),
        }


class NeuralProcessor:
    def __init__(self):
        self.pathways: list[SynapticPathway] = []
        self.patterns: list[NeuralPattern] = []
        self.plasticity = BrainPlasticityModel()
        self.activation_history = []
        self._init_default_pathways()

    def _init_default_pathways(self):
        connections = [
            ("auditory", "wernicke", 0.8, 1.0),
            ("wernicke", "broca", 0.7, 2.0),
            ("broca", "motor", 0.6, 3.0),
            ("visual", "temporal", 0.75, 1.5),
            ("temporal", "hippocampus", 0.5, 5.0),
            ("hippocampus", "prefrontal", 0.4, 8.0),
            ("prefrontal", "motor", 0.3, 10.0),
        ]
        for src, tgt, strength, latency in connections:
            self.pathways.append(SynapticPathway(
                source_region=src, target_region=tgt,
                strength=strength, latency_ms=latency,
            ))

    def process_thought(self, text: str) -> ThoughtEmbedding:
        embedding = ThoughtEmbedding(
            text=text,
            vector=[random.uniform(-1, 1) for _ in range(64)],
            emotional_valence=random.uniform(0.3, 0.8),
            semantic_density=min(1.0, len(text.split()) / 20),
            novelty=random.uniform(0.1, 0.9),
        )
        pattern = NeuralPattern(
            neurons_involved=[random.choice(["auditory", "visual", "prefrontal"]) for _ in range(5)],
            coherence=embedding.semantic_density,
        )
        self.patterns.append(pattern)
        self.plasticity.learn_pattern(pattern)

        for pathway in self.pathways:
            pathway.transmit(embedding.semantic_density)
            if embedding.semantic_density > 0.6:
                pathway.strengthen(0.02)

        return embedding

    def get_status(self) -> dict:
        return {
            "pathways": len(self.pathways),
            "patterns_formed": len(self.patterns),
            "avg_synaptic_strength": sum(p.strength for p in self.pathways) / max(len(self.pathways), 1),
            "plasticity": self.plasticity.get_plasticity_status(),
        }
