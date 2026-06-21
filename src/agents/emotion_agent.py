import re
import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage, EmotionProfile
from .base import BaseAgent

logger = logging.getLogger(__name__)


class EmotionAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.emotion_keywords = {
            "happy": ["great", "amazing", "wonderful", "excellent", "fantastic", "love", "beautiful", "awesome", "joy", "celebrate", "congratulations", "thank"],
            "sad": ["sad", "unfortunate", "unfortunately", "sorry", "regret", "miss", "loss", "cry", "grief", "heartbroken", "disappointed"],
            "angry": ["angry", "furious", "outrage", "terrible", "horrible", "hate", "awful", "disgusting", "ridiculous", "unacceptable", "frustrated"],
            "excited": ["exciting", "thrilled", "incredible", "spectacular", "breathtaking", "unstoppable", "revolutionary", "breakthrough"],
            "surprised": ["surprise", "shock", "unexpected", "unbelievable", "stunning", "astonishing", "extraordinary", "remarkable"],
            "fearful": ["scared", "afraid", "terrified", "dangerous", "threat", "worry", "anxious", "nervous", "panic", "alarming"],
            "neutral": ["the", "is", "a", "an", "this", "that", "it", "and", "or", "but", "so", "if", "then"],
        }
        self.punctuation_energy = {
            "!": 0.8, "?": 0.5, ".": 0.0, ",": -0.1, "...": 0.3,
        }

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            text = message.payload.get("translated_text", "") or message.payload.get("transcript", "")
            original_audio = message.payload.get("audio_prosody", {})

            emotion = self._detect_emotion(text)
            valence, arousal, dominance = self._vad_values(emotion)
            pitch_shift, speed_factor = self._prosody_adjustments(emotion, original_audio)

            profile = EmotionProfile(
                emotion=emotion,
                valence=valence,
                arousal=arousal,
                dominance=dominance,
                pitch_shift=pitch_shift,
                speed_factor=speed_factor,
            )
            context.emotion = profile
            context.current_stage = PipelineStage.EMOTION

            resp = self.build_response(AgentRole.EMOTION, {
                "emotion": emotion,
                "valence": valence,
                "arousal": arousal,
                "dominance": dominance,
                "pitch_shift": pitch_shift,
                "speed_factor": speed_factor,
                "intensity": self._compute_intensity(text),
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.EMOTION, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _detect_emotion(self, text: str) -> str:
        scores = {e: 0 for e in self.emotion_keywords}
        lower = text.lower()
        for emotion, keywords in self.emotion_keywords.items():
            for kw in keywords:
                if kw in lower:
                    scores[emotion] += 1
        excitement = re.findall(r'!+', text)
        if excitement:
            scores["excited"] += len(excitement) * 2
        questions = re.findall(r'\?+', text)
        if questions:
            scores["surprised"] += len(questions)

        best = max(scores, key=scores.get)
        if scores[best] == 0:
            return "neutral"
        return best

    def _vad_values(self, emotion: str) -> tuple:
        mapping = {
            "happy": (0.85, 0.75, 0.70),
            "sad": (0.15, 0.25, 0.30),
            "angry": (0.20, 0.90, 0.85),
            "excited": (0.90, 0.95, 0.80),
            "surprised": (0.60, 0.80, 0.50),
            "fearful": (0.10, 0.85, 0.20),
            "neutral": (0.50, 0.50, 0.50),
        }
        return mapping.get(emotion, (0.5, 0.5, 0.5))

    def _prosody_adjustments(self, emotion: str, audio_prosody: dict) -> tuple:
        mapping = {
            "happy": (1.05, 1.10),
            "sad": (0.90, 0.85),
            "angry": (1.15, 1.05),
            "excited": (1.10, 1.15),
            "surprised": (1.20, 1.10),
            "fearful": (1.15, 0.95),
            "neutral": (1.00, 1.00),
        }
        return mapping.get(emotion, (1.0, 1.0))

    def _compute_intensity(self, text: str) -> float:
        exclams = text.count("!")
        caps = sum(1 for c in text if c.isupper()) / max(len(text), 1)
        return min(1.0, (exclams * 0.2 + caps * 2.0))
