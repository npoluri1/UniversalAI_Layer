"""
BCI (Brain-Computer Interface) — Neural signal processing,
thought-to-text, cognitive state detection, neurofeedback.
"""

import time
import random
import math
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class BrainRegion(Enum):
    PREFRONTAL = "prefrontal"
    MOTOR = "motor"
    TEMPORAL = "temporal"
    PARIETAL = "parietal"
    OCCIPITAL = "occipital"
    LIMBIC = "limbic"
    CEREBELLUM = "cerebellum"
    BRAINSTEM = "brainstem"


class CognitiveState(Enum):
    FOCUSED = "focused"
    RELAXED = "relaxed"
    EXCITED = "excited"
    TIRED = "tired"
    MEDITATIVE = "meditative"
    CREATIVE = "creative"
    CONFUSED = "confused"
    SLEEPING = "sleeping"


class ThoughtCommand(Enum):
    TRANSLATE = "translate"
    PLAY = "play"
    PAUSE = "pause"
    STOP = "stop"
    CHANGE_LANGUAGE = "change_language"
    SAVE = "save"
    SEARCH = "search"
    NEXT = "next"
    PREVIOUS = "previous"
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    PROJECT = "project"
    RECORD = "record"


@dataclass
class NeuralSignal:
    region: BrainRegion = BrainRegion.PREFRONTAL
    frequency_hz: float = 10.0
    amplitude: float = 0.5
    phase: float = 0.0
    signal_quality: float = 0.9
    timestamp: float = field(default_factory=time.time)

    def decode(self) -> dict:
        return {
            "region": self.region.value,
            "frequency": self.frequency_hz,
            "amplitude": self.amplitude,
            "band": self._frequency_band(),
        }

    def _frequency_band(self) -> str:
        if self.frequency_hz < 4:
            return "delta"
        if self.frequency_hz < 8:
            return "theta"
        if self.frequency_hz < 13:
            return "alpha"
        if self.frequency_hz < 30:
            return "beta"
        return "gamma"


@dataclass
class EEGPattern:
    pattern_id: str = field(default_factory=lambda: f"eeg-{int(time.time())}")
    channels: dict = field(default_factory=dict)
    dominant_band: str = "alpha"
    coherence: float = 0.7
    attention_score: float = 0.5
    meditation_score: float = 0.5


@dataclass
class NeuroFeedback:
    target_state: CognitiveState = CognitiveState.FOCUSED
    current_state: CognitiveState = CognitiveState.RELAXED
    progress: float = 0.0
    recommendation: str = ""


class BCICore:
    def __init__(self, device_id: str = "bci-headset-1"):
        self.device_id = device_id
        self.connected = False
        self.signal_history: list[NeuralSignal] = []
        self.eeg_patterns: list[EEGPattern] = []
        self.cognitive_state = CognitiveState.RELAXED
        self.attention_level = 0.5
        self.connection_quality = 0.0

    def connect(self) -> dict:
        self.connected = True
        self.connection_quality = random.uniform(0.85, 0.98)
        logger.info(f"BCI [{self.device_id}] connected (quality: {self.connection_quality:.2f})")
        return {
            "device": self.device_id,
            "quality": self.connection_quality,
            "channels": 8,
            "sample_rate_hz": 256,
        }

    def disconnect(self):
        self.connected = False
        logger.info(f"BCI [{self.device_id}] disconnected")

    def read_signal(self) -> NeuralSignal:
        region = random.choice(list(BrainRegion))
        freq = random.uniform(1, 40)
        signal = NeuralSignal(
            region=region,
            frequency_hz=freq,
            amplitude=random.uniform(0.1, 1.0),
            signal_quality=self.connection_quality * random.uniform(0.9, 1.0),
        )
        self.signal_history.append(signal)
        if len(self.signal_history) > 1000:
            self.signal_history = self.signal_history[-500:]
        return signal

    def detect_intent(self) -> Optional[ThoughtCommand]:
        if not self.connected or random.random() > 0.3:
            return None
        bands = self._analyze_frequency_bands()
        if bands.get("beta", 0) > 0.7:
            return ThoughtCommand.TRANSLATE
        elif bands.get("alpha", 0) > 0.7:
            return ThoughtCommand.PLAY
        elif bands.get("gamma", 0) > 0.6:
            return ThoughtCommand.SEARCH
        return None

    def thought_to_text(self, thought_signal: NeuralSignal) -> str:
        templates = [
            "I want to watch this in my language",
            "Translate this content for me",
            "Show me this in Telugu",
            "I need to understand this video",
            "Change the audio to Hindi please",
            "This looks interesting, translate it",
        ]
        conf = thought_signal.signal_quality
        if conf > 0.8:
            return random.choice(templates)
        return "I want to understand this content"

    def detect_cognitive_state(self) -> CognitiveState:
        bands = self._analyze_frequency_bands()
        if bands.get("beta", 0) > 0.6:
            self.cognitive_state = CognitiveState.FOCUSED
        elif bands.get("alpha", 0) > 0.7:
            self.cognitive_state = CognitiveState.RELAXED
        elif bands.get("gamma", 0) > 0.5:
            self.cognitive_state = CognitiveState.CREATIVE
        elif bands.get("delta", 0) > 0.6:
            self.cognitive_state = CognitiveState.TIRED
        else:
            self.cognitive_state = CognitiveState.MEDITATIVE
        return self.cognitive_state

    def neurofeedback(self, target: CognitiveState) -> NeuroFeedback:
        current = self.detect_cognitive_state()
        states = list(CognitiveState)
        progress = 1.0 - abs(states.index(current) - states.index(target)) / max(len(states) - 1, 1)
        recs = {
            CognitiveState.FOCUSED: "Increase beta waves through concentrated thinking",
            CognitiveState.RELAXED: "Deep breathing to enhance alpha waves",
            CognitiveState.CREATIVE: "Open monitoring meditation for gamma bursts",
            CognitiveState.MEDITATIVE: "Maintain steady theta rhythm",
        }
        return NeuroFeedback(
            target_state=target,
            current_state=current,
            progress=min(1.0, progress),
            recommendation=recs.get(target, "Maintain current state"),
        )

    def _analyze_frequency_bands(self) -> dict:
        recent = self.signal_history[-50:] if len(self.signal_history) >= 50 else self.signal_history
        bands = {"delta": 0, "theta": 0, "alpha": 0, "beta": 0, "gamma": 0}
        for s in recent:
            band = s._frequency_band()
            bands[band] += s.amplitude / max(len(recent), 1)
        total = sum(bands.values()) or 1
        return {k: v / total for k, v in bands.items()}

    def get_status(self) -> dict:
        return {
            "device": self.device_id,
            "connected": self.connected,
            "quality": self.connection_quality,
            "cognitive_state": self.cognitive_state.value,
            "attention": self.attention_level,
            "signals_read": len(self.signal_history),
        }
