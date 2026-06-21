import json
import os
import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, UserPreference
from .base import BaseAgent

logger = logging.getLogger(__name__)


class PersonalizationAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.profiles = {}
        self.profile_path = config.parameters.get("profile_path", "data/cache/user_profiles.json")

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            user_id = message.payload.get("user_id", "default")
            detected_language = message.payload.get("detected_language", "en")

            prefs = self._load_or_create_profile(user_id, message.payload)
            context.user_preference = prefs
            context.language_profile.target_language = prefs.native_language

            learning_progress = self._track_progress(user_id, detected_language)
            recommendations = self._generate_recommendations(prefs, detected_language)

            resp = self.build_response(AgentRole.PERSONALIZATION, {
                "user_id": user_id,
                "native_language": prefs.native_language,
                "target_language": prefs.native_language,
                "voice_preservation": prefs.voice_preservation,
                "emotion_preservation": prefs.emotion_preservation,
                "lip_sync_enabled": prefs.lip_sync_enabled,
                "auto_detect": prefs.auto_detect,
                "learning_progress": learning_progress,
                "recommendations": recommendations,
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.PERSONALIZATION, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _load_or_create_profile(self, user_id: str, payload: dict) -> UserPreference:
        if user_id in self.profiles:
            return self.profiles[user_id]

        prefs = UserPreference(
            user_id=user_id,
            native_language=payload.get("native_language", "en"),
            voice_preservation=payload.get("voice_preservation", True),
            emotion_preservation=payload.get("emotion_preservation", True),
            lip_sync_enabled=payload.get("lip_sync_enabled", True),
            auto_detect=payload.get("auto_detect", True),
        )
        self.profiles[user_id] = prefs
        return prefs

    def _track_progress(self, user_id: str, lang: str) -> dict:
        return {
            "languages_exposed": [lang],
            "content_hours": 0.5,
            "preferred_genres": ["technology", "education"],
            "comprehension_score": 0.75,
        }

    def _generate_recommendations(self, prefs: UserPreference, detected: str) -> list:
        recs = []
        if prefs.native_language != detected:
            recs.append(f"Translating {detected} to {prefs.native_language}")
        if prefs.voice_preservation:
            recs.append("Original speaker voice will be preserved")
        if prefs.emotion_preservation:
            recs.append("Emotional tone will be maintained in translation")
        return recs
