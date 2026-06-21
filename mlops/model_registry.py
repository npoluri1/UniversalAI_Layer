import time
import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class ModelStage(Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"


@dataclass
class ModelVersion:
    name: str
    version: int
    stage: ModelStage = ModelStage.DEVELOPMENT
    run_id: str = ""
    metrics: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    artifact_uri: str = ""
    description: str = ""


class ModelRegistry:
    def __init__(self):
        self.models: dict[str, list[ModelVersion]] = {}
        self._init_defaults()

    def _init_defaults(self):
        for model_name in ["universal-translator", "emotion-classifier", "voice-cloner", "lip-sync-generator"]:
            self.models[model_name] = []

    def register(self, name: str, run_id: str, stage: ModelStage = ModelStage.DEVELOPMENT,
                 metrics: dict = None, params: dict = None) -> ModelVersion:
        version = len(self.models.get(name, [])) + 1
        mv = ModelVersion(name=name, version=version, stage=stage, run_id=run_id,
                          metrics=metrics or {}, params=params or {})
        if name not in self.models:
            self.models[name] = []
        self.models[name].append(mv)
        logger.info(f"Registered {name} v{version} ({stage.value}) from run {run_id[:8]}")
        return mv

    def promote(self, name: str, version: int, stage: ModelStage):
        for mv in self.models.get(name, []):
            if mv.version == version:
                mv.stage = stage
                logger.info(f"Promoted {name} v{version} -> {stage.value}")
                return mv
        return None

    def get_latest(self, name: str, stage: ModelStage = ModelStage.PRODUCTION) -> Optional[ModelVersion]:
        versions = [v for v in self.models.get(name, []) if v.stage == stage]
        return max(versions, key=lambda v: v.version) if versions else None

    def list_models(self) -> dict:
        return {
            name: [{"version": v.version, "stage": v.stage.value, "run_id": v.run_id[:12], "metrics": v.metrics}
                   for v in versions[-5:]]
            for name, versions in self.models.items()
        }

    def get_status(self) -> dict:
        total = sum(len(v) for v in self.models.values())
        prod = sum(1 for versions in self.models.values() for v in versions if v.stage == ModelStage.PRODUCTION)
        return {"total_models": len(self.models), "total_versions": total, "production_versions": prod}


class FeatureStore:
    def __init__(self):
        self.features: dict = {}
        self._init_defaults()

    def _init_defaults(self):
        self.features = {
            "translation_features": ["source_embedding", "target_embedding", "attention_mask", "lang_pair_id"],
            "emotion_features": ["prosody_vector", "f0_contour", "energy_envelope", "spectral_features"],
            "voice_features": ["speaker_embedding", "pitch_profile", "timbre_vector", "rhythm_pattern"],
        }

    def get_features(self, feature_group: str) -> list:
        return self.features.get(feature_group, [])

    def register_feature_group(self, name: str, features: list):
        self.features[name] = features

    def get_status(self) -> dict:
        return {"feature_groups": len(self.features), "total_features": sum(len(v) for v in self.features.values())}
