import hashlib
import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage, VoiceProfile
from .base import BaseAgent

logger = logging.getLogger(__name__)


class VoiceCloneAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.voice_cache = {}
        self.clone_quality = "high"

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            translated_text = message.payload.get("translated_text", "")
            emotion_data = message.payload.get("emotion", "neutral")
            source_voice = message.payload.get("source_voice", {})

            voice_id = source_voice.get("voice_id", "default")
            speaker = source_voice.get("speaker_name", "unknown")
            language = context.language_profile.target_language

            voice_profile = self._clone_voice(voice_id, speaker, language, source_voice)
            audio_segments = self._synthesize_with_voice(translated_text, voice_profile, emotion_data)

            context.voice = voice_profile
            context.current_stage = PipelineStage.VOICE

            resp = self.build_response(AgentRole.VOICE_CLONE, {
                "voice_id": voice_profile.voice_id,
                "speaker_name": voice_profile.speaker_name,
                "target_language": language,
                "audio_segments": audio_segments,
                "clone_quality": self.clone_quality,
                "duration_estimate": len(translated_text.split()) * 0.3,
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.VOICE_CLONE, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _clone_voice(self, voice_id: str, speaker: str, lang: str, source: dict) -> VoiceProfile:
        cache_key = f"{voice_id}:{lang}"
        if cache_key in self.voice_cache:
            return self.voice_cache[cache_key]

        profile = VoiceProfile(
            voice_id=voice_id or hashlib.md5(speaker.encode()).hexdigest()[:12],
            speaker_name=speaker,
            pitch=source.get("pitch", 1.0),
            speed=source.get("speed", 1.0),
            timbre_embedding=list(range(128)),
            language=lang,
        )
        self.voice_cache[cache_key] = profile
        return profile

    def _synthesize_with_voice(self, text: str, voice: VoiceProfile, emotion: str) -> list:
        words = text.split()
        segments = []
        chunk_size = max(1, len(words) // 5)
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i+chunk_size])
            segments.append({
                "text": chunk,
                "pitch": voice.pitch,
                "speed": voice.speed,
                "emotion": emotion,
                "duration_estimate": len(chunk.split()) * 0.3,
            })
        return segments
