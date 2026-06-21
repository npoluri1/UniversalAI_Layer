import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage, MediaChunk, LanguageProfile
from .base import BaseAgent

logger = logging.getLogger(__name__)


class SpeechAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.supported_formats = ["wav", "mp3", "ogg", "flac", "webm"]

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            audio_data = message.payload.get("audio_bytes")
            source_lang = message.payload.get("source_language", "auto")
            raw_text = message.payload.get("raw_text", "")

            if source_lang == "auto":
                detected_lang = self._detect_language(raw_text or self._simulate_asr(audio_data))
            else:
                detected_lang = source_lang

            transcript = raw_text or self._simulate_asr(audio_data)
            confidence = 0.95 if raw_text else 0.87

            result_payload = {
                "transcript": transcript,
                "detected_language": detected_lang,
                "confidence": confidence,
                "duration_seconds": message.payload.get("duration", 1.0),
                "segments": self._segment_text(transcript),
            }
            context.language_profile.source_language = detected_lang
            context.current_stage = PipelineStage.SPEECH

            resp = self.build_response(AgentRole.SPEECH, result_payload)
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.SPEECH, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _detect_language(self, text: str) -> str:
        lang_map = {
            "como": "es", "hola": "es", "gracias": "es",
            "bonjour": "fr", "merci": "fr", "comment": "fr",
            "hallo": "de", "danke": "de", "guten": "de",
            "namaste": "hi", "dhanyavad": "hi", "kaise": "hi",
            "vanakkam": "ta", "nandri": "ta", "eppadi": "ta",
            "konnichiwa": "ja", "arigato": "ja",
            "nihao": "zh", "xiexie": "zh",
            "annyeong": "ko", "kamsahamnida": "ko",
        }
        lower = text.lower()
        for keyword, lang in lang_map.items():
            if keyword in lower:
                return lang
        return "en"

    def _simulate_asr(self, audio_bytes) -> str:
        return "This is a simulated transcription of the audio content for demonstration purposes."

    def _segment_text(self, text: str, max_words: int = 20) -> list:
        words = text.split()
        return [" ".join(words[i:i+max_words]) for i in range(0, len(words), max_words)]
