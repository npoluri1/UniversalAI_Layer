import re
import time
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


PROFANITY_LIST = ["badword", "profanity", "offensive", "slur", "curse", "foul", "obscene"]


class ProfanityFilter:
    def __init__(self, custom_words: list[str] = None):
        self.words = set(w.lower() for w in (custom_words or []) + PROFANITY_LIST)
        self.patterns = [re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE) for w in self.words]

    def contains_profanity(self, text: str) -> bool:
        return any(p.search(text) for p in self.patterns)

    def mask(self, text: str, replacement: str = "***") -> str:
        result = text
        for p in self.patterns:
            result = p.sub(replacement, result)
        return result

    def list_matches(self, text: str) -> list[str]:
        return [w for w in self.words if w in text.lower()]


class PIIMasker:
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
    PHONE_PATTERN = re.compile(r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b')
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    CC_PATTERN = re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b')
    IP_PATTERN = re.compile(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b')
    NRIC_PATTERN = re.compile(r'\b[STFGM]\d{7}[A-Za-z]\b')

    def __init__(self, patterns: dict[str, re.Pattern] = None):
        self.patterns = patterns or {
            "EMAIL": self.EMAIL_PATTERN,
            "PHONE": self.PHONE_PATTERN,
            "SSN": self.SSN_PATTERN,
            "CREDIT_CARD": self.CC_PATTERN,
            "IP_ADDRESS": self.IP_PATTERN,
            "NRIC": self.NRIC_PATTERN,
        }

    def mask(self, text: str, replacements: dict[str, str] = None) -> tuple[str, list[dict]]:
        result = text
        found = []
        for pii_type, pattern in self.patterns.items():
            for match in pattern.finditer(text):
                value = match.group()
                replacement = replacements.get(pii_type, f"[REDACTED_{pii_type}]") if replacements else f"[REDACTED_{pii_type}]"
                result = result.replace(value, replacement)
                found.append({"type": pii_type, "original_len": len(value)})
        return result, found


@dataclass
class ModerationResult:
    passed: bool = True
    profanity_found: list = field(default_factory=list)
    pii_found: list = field(default_factory=list)
    sensitive_topics: list = field(default_factory=list)
    flagged: bool = False
    masked_text: str = ""

    def summary(self) -> dict:
        return {
            "passed": self.passed,
            "profanity": len(self.profanity_found),
            "pii": len(self.pii_found),
            "sensitive_topics": self.sensitive_topics,
            "flagged": self.flagged,
        }


SENSITIVE_TOPICS = ["violence", "hate speech", "discrimination", "illegal", "weapon", "drug", "terrorism", "self-harm"]


class ContentModerator:
    def __init__(self):
        self.profanity = ProfanityFilter()
        self.pii = PIIMasker()
        self.sensitive_patterns = [re.compile(rf"\b{re.escape(t)}\b", re.IGNORECASE) for t in SENSITIVE_TOPICS]

    def moderate(self, text: str, mask_pii: bool = True, mask_profanity: bool = True) -> ModerationResult:
        result = ModerationResult()
        profanity_matches = self.profanity.list_matches(text)
        masked = text
        if profanity_matches and mask_profanity:
            masked = self.profanity.mask(masked)
            result.profanity_found = profanity_matches
            result.flagged = True
        if mask_pii:
            masked, pii_found = self.pii.mask(masked)
            if pii_found:
                result.pii_found = pii_found
                result.flagged = True
        sensitive = [t for t in SENSITIVE_TOPICS if any(p.search(text) for p in self.sensitive_patterns)]
        if sensitive:
            result.sensitive_topics = sensitive
            result.flagged = True
        result.passed = not result.flagged
        result.masked_text = masked
        return result

    def get_status(self) -> dict:
        return {"profanity_words": len(self.profanity.words), "pii_patterns": len(self.pii.patterns)}
