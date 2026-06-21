import time
import uuid
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class QualityScore:
    overall: float = 1.0
    fluency: float = 1.0
    adequacy: float = 1.0
    terminology: float = 1.0
    grammar: float = 1.0
    consistency: float = 1.0

    def details(self) -> dict:
        return {
            "overall": round(self.overall, 3),
            "fluency": round(self.fluency, 3),
            "adequacy": round(self.adequacy, 3),
            "terminology": round(self.terminology, 3),
            "grammar": round(self.grammar, 3),
            "consistency": round(self.consistency, 3),
        }


class ConfidenceScorer:
    def __init__(self):
        self.min_confidence = 0.0

    def score(self, source_len: int, translation_len: int, model_confidence: float = 0.95) -> QualityScore:
        length_ratio = min(translation_len / max(source_len, 1), 3.0)
        length_penalty = max(0, 1 - abs(1 - length_ratio / 2) * 0.1)
        return QualityScore(
            overall=model_confidence * length_penalty,
            fluency=model_confidence * 0.98,
            adequacy=model_confidence * length_penalty,
            consistency=model_confidence * 0.97,
        )


class HumanReviewQueue:
    def __init__(self):
        self.queue: list = []
        self.reviews: list = []

    def enqueue(self, translation_id: str, source: str, translated: str, confidence: float):
        self.queue.append({"translation_id": translation_id, "source": source, "translated": translated, "confidence": confidence, "queued_at": time.time()})

    def submit_review(self, translation_id: str, approved: bool, reviewer: str, feedback: str = "", corrected: str = ""):
        entry = next((e for e in self.queue if e["translation_id"] == translation_id), None)
        if entry:
            entry["status"] = "approved" if approved else "rejected"
            entry["reviewer"] = reviewer
            entry["feedback"] = feedback
            entry["corrected"] = corrected or entry["translated"]
            entry["reviewed_at"] = time.time()
            self.reviews.append(entry)
            self.queue = [e for e in self.queue if e["translation_id"] != translation_id]

    def get_queue_size(self) -> int:
        return len(self.queue)


class QualityEstimator:
    def __init__(self):
        self.scorer = ConfidenceScorer()
        self.review_queue = HumanReviewQueue()

    def estimate(self, source: str, translation: str, model_confidence: float = 0.95) -> QualityScore:
        return self.scorer.score(len(source), len(translation), model_confidence)

    def flag_for_review(self, translation_id: str, source: str, translated: str, score: QualityScore):
        if score.overall < 0.80:
            self.review_queue.enqueue(translation_id, source, translated, score.overall)
            logger.info(f"Translation {translation_id} flagged for review (score: {score.overall:.3f})")
            return True
        return False

    def get_status(self) -> dict:
        return {"pending_review": self.review_queue.get_queue_size(), "reviews_completed": len(self.review_queue.reviews)}
