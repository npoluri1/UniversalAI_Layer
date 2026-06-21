import re
import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext
from .base import BaseAgent

logger = logging.getLogger(__name__)


class ContextAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.slang_db = {
            "gonna": "going to", "wanna": "want to", "gotta": "got to",
            "lemme": "let me", "gimme": "give me", "kinda": "kind of",
            "sorta": "sort of", "lotta": "lot of", "dunno": "do not know", "outta": "out of", "cuz": "because",
            "tho": "though", "sup": "what is up", "ya": "you",
        }
        self.idiom_db = {
            "piece of cake": "very easy",
            "break a leg": "good luck",
            "hit the nail on the head": "exactly right",
            "under the weather": "feeling ill",
            "once in a blue moon": "rarely",
        }

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            transcript = message.payload.get("transcript", "")
            source_lang = message.payload.get("detected_language", "en")
            topic = message.payload.get("topic", "general")

            normalized = self._normalize_slang(transcript)
            idioms = self._detect_idioms(transcript)
            entities = self._extract_entities(transcript)
            domain_terms = self._domain_specific_terms(normalized, topic)

            context_payload = {
                "normalized_text": normalized,
                "idioms_detected": idioms,
                "entities": entities,
                "domain_terms": domain_terms,
                "cultural_notes": self._cultural_context(source_lang, idioms),
                "formality_score": self._compute_formality(normalized),
            }

            resp = self.build_response(AgentRole.CONTEXT, context_payload)
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.CONTEXT, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _normalize_slang(self, text: str) -> str:
        result = text
        for slang, formal in self.slang_db.items():
            result = re.sub(rf'\b{slang}\b', formal, result, flags=re.IGNORECASE)
        return result

    def _detect_idioms(self, text: str) -> list:
        found = []
        lower = text.lower()
        for idiom in self.idiom_db:
            if idiom in lower:
                found.append({"idiom": idiom, "meaning": self.idiom_db[idiom], "position": lower.index(idiom)})
        return found

    def _extract_entities(self, text: str) -> dict:
        return {
            "numbers": re.findall(r'\d+', text),
            "emails": re.findall(r'\S+@\S+', text),
            "urls": re.findall(r'https?://\S+', text),
            "capitalized_words": re.findall(r'\b[A-Z][a-z]+\b', text),
        }

    def _domain_specific_terms(self, text: str, domain: str) -> list:
        domains = {
            "technology": ["AI", "API", "algorithm", "neural", "cloud", "data", "model"],
            "education": ["lesson", "course", "learn", "teach", "study", "exam"],
            "healthcare": ["doctor", "hospital", "medicine", "symptom", "diagnosis"],
            "finance": ["money", "stock", "investment", "bank", "market", "loan"],
        }
        terms = []
        for kw in domains.get(domain, []):
            if kw.lower() in text.lower():
                terms.append(kw)
        return terms

    def _cultural_context(self, lang: str, idioms: list) -> list:
        notes = []
        if lang == "hi":
            notes.append("Hindi often uses honorifics (ji, sahab) showing respect")
        elif lang == "ja":
            notes.append("Japanese has formal/informal speech levels (keigo)")
        elif lang == "ko":
            notes.append("Korean uses honorific verb endings")
        for idiom in idioms:
            notes.append(f"Idiom '{idiom['idiom']}' ({idiom['meaning']}) may need cultural adaptation")
        return notes

    def _compute_formality(self, text: str) -> float:
        informal_markers = len(re.findall(r'\b(gonna|wanna|gotta|dunno|cuz|tho|sup)\b', text.lower()))
        total_words = len(text.split())
        if total_words == 0:
            return 0.5
        return max(0.0, min(1.0, 1.0 - (informal_markers / max(total_words * 0.1, 1))))
