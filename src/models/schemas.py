import uuid
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class AgentRole(str, Enum):
    SPEECH = "speech"
    TRANSLATION = "translation"
    CONTEXT = "context"
    EMOTION = "emotion"
    VOICE_CLONE = "voice_clone"
    LIP_SYNC = "lip_sync"
    STREAMING = "streaming"
    COMPLIANCE = "compliance"
    PERSONALIZATION = "personalization"
    AGI_ORCHESTRATOR = "agi_orchestrator"
    QUANTUM = "quantum"
    HPC = "hpc"
    NEURAL = "neural"
    PROJECTION = "projection"
    ROBOTICS = "robotics"
    INPUT = "input"
    SUPERVISOR = "supervisor"


class AgentStatus(str, Enum):
    IDLE = "idle"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING = "waiting"


class PlatformType(str, Enum):
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    PODCAST = "podcast"
    TIKTOK = "tiktok"
    TWITTER = "twitter"
    NETFLIX = "netflix"
    ZOOM = "zoom"
    GENERIC = "generic"


class PipelineStage(str, Enum):
    INPUT = "input"
    SPEECH = "speech"
    CONTEXT = "context"
    TRANSLATION = "translation"
    EMOTION = "emotion"
    VOICE = "voice"
    LIP = "lip"
    STREAM = "stream"
    ROBOTICS = "robotics"
    COMPLETED = "completed"


@dataclass
class AgentMessage:
    agent_id: str
    role: AgentRole
    status: AgentStatus
    payload: dict = field(default_factory=dict)
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class MediaChunk:
    chunk_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    audio_bytes: Optional[bytes] = None
    video_bytes: Optional[bytes] = None
    text: Optional[str] = None
    language: Optional[str] = None
    start_time: float = 0.0
    end_time: float = 0.0
    sequence: int = 0
    metadata: dict = field(default_factory=dict)


@dataclass
class EmotionProfile:
    emotion: str = "neutral"
    valence: float = 0.5
    arousal: float = 0.5
    dominance: float = 0.5
    pitch_shift: float = 0.0
    speed_factor: float = 1.0


@dataclass
class VoiceProfile:
    voice_id: str = ""
    speaker_name: str = "unknown"
    pitch: float = 1.0
    speed: float = 1.0
    timbre_embedding: Optional[list] = None
    language: str = "en"


@dataclass
class LanguageProfile:
    source_language: str = "en"
    target_language: str = "hi"
    confidence: float = 0.0
    dialect: Optional[str] = None


@dataclass
class TranslationResult:
    source_text: str = ""
    translated_text: str = ""
    source_language: str = "en"
    target_language: str = "hi"
    confidence: float = 0.0
    alternatives: list = field(default_factory=list)


@dataclass
class UserPreference:
    user_id: str = "default"
    native_language: str = "en"
    learned_languages: list = field(default_factory=list)
    voice_preservation: bool = True
    emotion_preservation: bool = True
    lip_sync_enabled: bool = True
    auto_detect: bool = True
    preferred_voice_id: Optional[str] = None


@dataclass
class ComplianceReport:
    passed: bool = True
    platform_rules: dict = field(default_factory=dict)
    copyright_status: str = "unknown"
    warnings: list = field(default_factory=list)


@dataclass
class StreamingPacket:
    audio_chunk: Optional[bytes] = None
    video_chunk: Optional[bytes] = None
    sequence: int = 0
    timestamp: float = field(default_factory=time.time)
    is_final: bool = False


@dataclass
class AgentConfig:
    agent_id: str
    role: AgentRole
    model_path: Optional[str] = None
    device: str = "cpu"
    max_retries: int = 3
    timeout_seconds: float = 30.0
    parameters: dict = field(default_factory=dict)


@dataclass
class PipelineContext:
    pipeline_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source: Optional[PlatformType] = None
    source_url: Optional[str] = None
    user_preference: UserPreference = field(default_factory=UserPreference)
    language_profile: LanguageProfile = field(default_factory=LanguageProfile)
    emotion: EmotionProfile = field(default_factory=EmotionProfile)
    voice: VoiceProfile = field(default_factory=VoiceProfile)
    compliance: ComplianceReport = field(default_factory=ComplianceReport)
    current_stage: PipelineStage = PipelineStage.INPUT
    chunks_processed: int = 0
    total_chunks: int = 0
    start_time: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)
