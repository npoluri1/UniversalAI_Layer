import time
import uuid
import difflib
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TMEntry:
    entry_id: str = field(default_factory=lambda: f"tm-{uuid.uuid4().hex[:8]}")
    source_text: str = ""
    target_text: str = ""
    source_lang: str = ""
    target_lang: str = ""
    domain: str = ""
    created_by: str = ""
    created_at: float = field(default_factory=time.time)
    usage_count: int = 1
    score: float = 1.0

    def similarity(self, text: str) -> float:
        return difflib.SequenceMatcher(None, self.source_text.lower(), text.lower()).ratio()


class FuzzyMatcher:
    def __init__(self, threshold: float = 0.75):
        self.threshold = threshold

    def find_best(self, text: str, entries: list[TMEntry]) -> Optional[TMEntry]:
        best = None
        best_score = self.threshold
        for entry in entries:
            score = entry.similarity(text)
            if score > best_score:
                best_score = score
                best = entry
        return best

    def find_all(self, text: str, entries: list[TMEntry], top_n: int = 5) -> list[tuple[TMEntry, float]]:
        scored = [(entry, entry.similarity(text)) for entry in entries if entry.similarity(text) >= self.threshold]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_n]


class TermDatabase:
    def __init__(self):
        self.terms: dict[str, dict[str, str]] = {}

    def add_term(self, source: str, target: str, lang_pair: str):
        key = lang_pair
        if key not in self.terms:
            self.terms[key] = {}
        self.terms[key][source.lower()] = target

    def lookup(self, text: str, lang_pair: str) -> Optional[str]:
        return self.terms.get(lang_pair, {}).get(text.lower())

    def apply_all(self, text: str, lang_pair: str) -> str:
        result = text
        for src, tgt in self.terms.get(lang_pair, {}).items():
            idx = result.lower().find(src)
            while idx != -1:
                result = result[:idx] + tgt + result[idx + len(src):]
                idx = result.lower().find(src, idx + len(tgt))
        return result


class TranslationMemory:
    def __init__(self):
        self.entries: list[TMEntry] = []
        self.matcher = FuzzyMatcher(threshold=0.75)
        self.terms = TermDatabase()

    def add(self, source: str, target: str, source_lang: str, target_lang: str, domain: str = "", user: str = "") -> TMEntry:
        existing = self.find_exact(source, source_lang, target_lang)
        if existing:
            existing.usage_count += 1
            return existing
        entry = TMEntry(source_text=source, target_text=target, source_lang=source_lang, target_lang=target_lang, domain=domain, created_by=user)
        self.entries.append(entry)
        return entry

    def find_exact(self, text: str, source_lang: str, target_lang: str) -> Optional[TMEntry]:
        for entry in self.entries:
            if entry.source_text == text and entry.source_lang == source_lang and entry.target_lang == target_lang:
                return entry
        return None

    def fuzzy_lookup(self, text: str, source_lang: str, target_lang: str) -> Optional[TMEntry]:
        candidates = [e for e in self.entries if e.source_lang == source_lang and e.target_lang == target_lang]
        if not candidates:
            candidates = self.entries
        return self.matcher.find_best(text, candidates)

    def fuzzy_search(self, text: str, lang_pair: str, top_n: int = 5) -> list:
        lang_src, lang_tgt = lang_pair.split("-") if "-" in lang_pair else (lang_pair, lang_pair)
        candidates = [e for e in self.entries if e.source_lang == lang_src and e.target_lang == lang_tgt] or self.entries
        return self.matcher.find_all(text, candidates, top_n)

    def suggest_translation(self, text: str, source_lang: str, target_lang: str) -> Optional[str]:
        match = self.fuzzy_lookup(text, source_lang, target_lang)
        if match:
            return match.target_text
        term_translation = self.terms.lookup(text, f"{source_lang}-{target_lang}")
        if term_translation:
            return term_translation
        return None

    def get_stats(self) -> dict:
        return {"entries": len(self.entries), "terms": sum(len(t) for t in self.terms.terms.values()), "languages": len(set((e.source_lang, e.target_lang) for e in self.entries))}
