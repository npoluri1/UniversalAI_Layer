import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage, TranslationResult
from .base import BaseAgent

logger = logging.getLogger(__name__)


class TranslationAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.translation_memory = {}

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            source_text = message.payload.get("transcript", "")
            source_lang = context.language_profile.source_language
            target_lang = context.language_profile.target_language
            context_hints = message.payload.get("context_hints", {})

            translated = self._translate(source_text, source_lang, target_lang, context_hints)
            alternatives = self._generate_alternatives(source_text, source_lang, target_lang)

            result = TranslationResult(
                source_text=source_text,
                translated_text=translated,
                source_language=source_lang,
                target_language=target_lang,
                confidence=0.92,
                alternatives=alternatives,
            )

            context.current_stage = PipelineStage.TRANSLATION

            resp = self.build_response(AgentRole.TRANSLATION, {
                "translated_text": result.translated_text,
                "source_language": result.source_language,
                "target_language": result.target_language,
                "confidence": result.confidence,
                "alternatives": result.alternatives,
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.TRANSLATION, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _translate(self, text: str, src: str, tgt: str, hints: dict) -> str:
        cache_key = f"{src}:{tgt}:{text}"
        if cache_key in self.translation_memory:
            return self.translation_memory[cache_key]

        simulated_translations = {
            ("en", "hi"): lambda t: f"[Hindi] {t} (अनुवादित)",
            ("en", "te"): lambda t: f"[Telugu] {t} (అనువదించబడింది)",
            ("en", "ta"): lambda t: f"[Tamil] {t} (மொழிபெயர்க்கப்பட்டது)",
            ("en", "es"): lambda t: f"[Spanish] {t} (traducido)",
            ("en", "fr"): lambda t: f"[French] {t} (traduit)",
            ("en", "de"): lambda t: f"[German] {t} (ubersetzt)",
            ("en", "ja"): lambda t: f"[Japanese] {t} (honyaku)",
            ("en", "zh"): lambda t: f"[Chinese] {t} (fanyi)",
            ("en", "ko"): lambda t: f"[Korean] {t} (beonyeok)",
        }

        translator = simulated_translations.get((src, tgt))
        if translator:
            result = translator(text)
        else:
            result = f"[{tgt}] {text}"

        self.translation_memory[cache_key] = result
        return result

    def _generate_alternatives(self, text: str, src: str, tgt: str) -> list:
        formal = self._translate(text, src, tgt, {"style": "formal"})
        casual = self._translate(text, src, tgt, {"style": "casual"})
        return [formal, casual]
