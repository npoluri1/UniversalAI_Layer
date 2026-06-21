"""
LangGraph Chains — Pre-built agent chains for translation, analysis,
moderation, and multi-step reasoning workflows.
"""

import time
import logging
from typing import Optional

from .core import AgentGraph, GraphExecutor, GraphState, NodeType

logger = logging.getLogger(__name__)


class TranslationChain:
    """A complete translation workflow as a LangGraph agent chain."""

    def __init__(self):
        self.graph = AgentGraph(name="translation-chain")
        self._build_graph()

    def _build_graph(self):
        """Build the translation chain graph."""
        def input_node(state: GraphState) -> dict:
            text = state.get("text", "")
            source = state.get("source_lang", "auto")
            target = state.get("target_lang", "hi")
            return {
                "source_text": text,
                "source_lang": source,
                "target_lang": target,
                "status": "input_received",
            }

        def detect_language_node(state: GraphState) -> dict:
            source = state.get("source_lang", "auto")
            state.get("source_text", "")
            detected = source if source != "auto" else "en"
            return {"detected_lang": detected, "status": "language_detected"}

        def translate_node(state: GraphState) -> dict:
            text = state.get("source_text", "")
            state.get("detected_lang", "en")
            tgt = state.get("target_lang", "hi")
            translated = f"[{tgt}] {text}"
            return {"translated_text": translated, "status": "translated"}

        def quality_check_node(state: GraphState) -> dict:
            src = state.get("source_text", "")
            tgt = state.get("translated_text", "")
            confidence = min(0.95, 0.7 + 0.25 * (len(src) / max(len(tgt), 1)))
            return {"confidence": confidence, "status": "quality_checked"}

        def should_post_process(state: GraphState) -> bool:
            return state.get("confidence", 0) < 0.8 or state.get("format", "") == "formal"

        def post_process_node(state: GraphState) -> dict:
            text = state.get("translated_text", "")
            formatted = text.strip()
            if formatted and not formatted.endswith((".", "!", "?")):
                formatted += "."
            return {"translated_text": formatted, "post_processed": True, "status": "post_processed"}

        self.graph.add_node("input", input_node, NodeType.INPUT, description="Receive translation request")
        self.graph.add_node("detect_language", detect_language_node, NodeType.AGENT, description="Detect source language")
        self.graph.add_node("translate", translate_node, NodeType.AGENT, description="Execute translation")
        self.graph.add_node("quality_check", quality_check_node, NodeType.AGENT, description="Check translation quality")
        self.graph.add_node("post_process", post_process_node, NodeType.AGENT, description="Post-process translation")
        self.graph.add_node("output", None, NodeType.OUTPUT, description="Return final translation")

        self.graph.set_entry_point("input")
        self.graph.add_edge("input", "detect_language")
        self.graph.add_edge("detect_language", "translate")
        self.graph.add_edge("translate", "quality_check")
        self.graph.add_edge("quality_check", "post_process", condition=should_post_process, label="low_quality")
        self.graph.add_edge("quality_check", "output", label="high_quality")
        self.graph.add_edge("post_process", "output")

    def run(self, text: str, source_lang: str = "auto", target_lang: str = "hi") -> dict:
        """Execute the translation chain."""
        state = GraphState(data={
            "text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
        })
        executor = GraphExecutor(self.graph)
        result = executor.execute(state)
        return {
            "translated_text": result.get("translated_text", ""),
            "confidence": result.get("confidence", 0),
            "status": result.get("status", "unknown"),
            "execution": executor.get_execution_report(),
        }


class AnalysisChain:
    """Multi-step analysis chain for content understanding."""

    def __init__(self):
        self.graph = AgentGraph(name="analysis-chain")
        self._build_graph()

    def _build_graph(self):
        def analyze_language(state: GraphState) -> dict:
            text = state.get("text", "")
            return {"word_count": len(text.split()), "char_count": len(text), "language": "en"}

        def analyze_sentiment(state: GraphState) -> dict:
            text = state.get("text", "").lower()
            positive = sum(1 for w in ["good", "great", "amazing", "excellent", "love", "wonderful"] if w in text)
            negative = sum(1 for w in ["bad", "terrible", "awful", "hate", "horrible"] if w in text)
            total = positive + negative
            sentiment = "neutral"
            if total > 0:
                sentiment = "positive" if positive > negative else "negative"
            return {"sentiment": sentiment, "positive_score": positive, "negative_score": negative}

        def extract_entities(state: GraphState) -> dict:
            text = state.get("text", "")
            import re
            emails = re.findall(r'\S+@\S+', text)
            urls = re.findall(r'https?://\S+', text)
            numbers = re.findall(r'\d+', text)
            return {"entities": {"emails": emails, "urls": urls, "numbers": numbers}}

        self.graph.add_node("input", None, NodeType.INPUT)
        self.graph.add_node("language_analysis", analyze_language, NodeType.AGENT)
        self.graph.add_node("sentiment_analysis", analyze_sentiment, NodeType.AGENT)
        self.graph.add_node("entity_extraction", extract_entities, NodeType.AGENT)
        self.graph.add_node("output", None, NodeType.OUTPUT)

        self.graph.set_entry_point("input")
        self.graph.add_edge("input", "language_analysis")
        self.graph.add_edge("input", "sentiment_analysis")
        self.graph.add_edge("input", "entity_extraction")
        self.graph.add_edge("language_analysis", "output")
        self.graph.add_edge("sentiment_analysis", "output")
        self.graph.add_edge("entity_extraction", "output")

    def run(self, text: str) -> dict:
        state = GraphState(data={"text": text})
        executor = GraphExecutor(self.graph)
        result = executor.execute(state)
        return {
            "word_count": result.get("word_count", 0),
            "sentiment": result.get("sentiment", "neutral"),
            "entities": result.get("entities", {}),
            "execution": executor.get_execution_report(),
        }


class ModerationChain:
    """Content moderation chain combining profanity, PII, and sensitive topic checks."""

    def __init__(self):
        self.graph = AgentGraph(name="moderation-chain")
        self._build_graph()

    def _build_graph(self):
        def check_profanity(state: GraphState) -> dict:
            text = state.get("text", "").lower()
            bad_words = ["badword", "profanity", "offensive"]
            found = [w for w in bad_words if w in text]
            return {"profanity_found": found, "has_profanity": len(found) > 0}

        def check_pii(state: GraphState) -> dict:
            text = state.get("text", "")
            import re
            emails = re.findall(r'\S+@\S+', text)
            return {"pii_found": len(emails) > 0, "pii_items": emails}

        def check_sensitive(state: GraphState) -> dict:
            text = state.get("text", "").lower()
            topics = ["violence", "hate", "illegal", "weapon", "drug"]
            found = [t for t in topics if t in text]
            return {"sensitive_topics": found}

        def route_decision(state: GraphState) -> bool:
            return state.get("has_profanity", False) or state.get("pii_found", False) or len(state.get("sensitive_topics", [])) > 0

        def flag_content(state: GraphState) -> dict:
            return {"moderation_passed": False, "action": "block", "reason": "Content policy violation"}

        def approve_content(state: GraphState) -> dict:
            return {"moderation_passed": True, "action": "allow"}

        self.graph.add_node("input", None, NodeType.INPUT)
        self.graph.add_node("profanity", check_profanity)
        self.graph.add_node("pii", check_pii)
        self.graph.add_node("sensitive", check_sensitive)
        self.graph.add_node("decision", None, NodeType.CONDITION)
        self.graph.add_node("flag", flag_content)
        self.graph.add_node("approve", approve_content)

        self.graph.set_entry_point("input")
        self.graph.add_edge("input", "profanity")
        self.graph.add_edge("input", "pii")
        self.graph.add_edge("input", "sensitive")
        self.graph.add_edge("profanity", "decision")
        self.graph.add_edge("pii", "decision")
        self.graph.add_edge("sensitive", "decision")
        self.graph.add_edge("decision", "flag", condition=route_decision, label="violation")
        self.graph.add_edge("decision", "approve", condition=lambda s: not route_decision(s), label="clean")

    def run(self, text: str) -> dict:
        state = GraphState(data={"text": text})
        executor = GraphExecutor(self.graph)
        result = executor.execute(state)
        return {
            "passed": result.get("moderation_passed", True),
            "action": result.get("action", "allow"),
            "profanity": result.get("profanity_found", []),
            "pii": result.get("pii_items", []),
            "sensitive_topics": result.get("sensitive_topics", []),
            "execution": executor.get_execution_report(),
        }
