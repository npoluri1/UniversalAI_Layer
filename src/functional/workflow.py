import time
import uuid
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class ReviewStage(Enum):
    QUEUED = "queued"
    AUTO_REVIEWED = "auto_reviewed"
    PENDING_HUMAN = "pending_human"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"


@dataclass
class ReviewTask:
    task_id: str = field(default_factory=lambda: f"rt-{uuid.uuid4().hex[:8]}")
    translation_id: str = ""
    source_text: str = ""
    translated_text: str = ""
    lang_pair: str = ""
    stage: ReviewStage = ReviewStage.QUEUED
    confidence: float = 0.0
    reviewer: str = ""
    comments: str = ""
    reviewed_at: Optional[float] = None
    created_at: float = field(default_factory=time.time)

    def approve(self, reviewer: str, comments: str = ""):
        self.stage = ReviewStage.APPROVED
        self.reviewer = reviewer
        self.comments = comments
        self.reviewed_at = time.time()

    def reject(self, reviewer: str, comments: str):
        self.stage = ReviewStage.REJECTED
        self.reviewer = reviewer
        self.comments = comments
        self.reviewed_at = time.time()


@dataclass
class ApprovalChain:
    chain_id: str = field(default_factory=lambda: f"ac-{uuid.uuid4().hex[:6]}")
    name: str = ""
    stages: list = field(default_factory=list)
    require_all: bool = True

    def add_stage(self, stage_name: str, reviewers: list[str], min_approvals: int = 1):
        self.stages.append({"name": stage_name, "reviewers": reviewers, "min_approvals": min_approvals})


class Pipeline:
    def __init__(self, stages: list[str] = None):
        self.stages = stages or ["detect", "translate", "quality_check", "post_process"]
        self.current_stage: int = 0
        self.results: dict = {}

    def advance(self, stage_name: str, result: dict = None):
        self.results[stage_name] = result
        self.current_stage = min(self.current_stage + 1, len(self.stages))
        return {"stage": stage_name, "index": self.current_stage, "total": len(self.stages), "complete": self.current_stage >= len(self.stages)}

    def reset(self):
        self.current_stage = 0
        self.results = {}


class WorkflowEngine:
    def __init__(self):
        self.chains: dict[str, ApprovalChain] = {}
        self.review_tasks: list[ReviewTask] = []
        self.pipelines: dict[str, Pipeline] = {}

    def create_chain(self, name: str, stages: list[dict] = None) -> ApprovalChain:
        chain = ApprovalChain(name=name)
        if stages:
            for s in stages:
                chain.add_stage(**s)
        self.chains[chain.chain_id] = chain
        return chain

    def create_review_task(self, translation_id: str, source: str, translated: str, lang_pair: str, confidence: float) -> ReviewTask:
        task = ReviewTask(translation_id=translation_id, source_text=source, translated_text=translated, lang_pair=lang_pair, confidence=confidence)
        if confidence >= 0.95:
            task.stage = ReviewStage.AUTO_REVIEWED
        elif confidence >= 0.80:
            task.stage = ReviewStage.PENDING_HUMAN
        self.review_tasks.append(task)
        return task

    def get_pending_tasks(self) -> list[ReviewTask]:
        return [t for t in self.review_tasks if t.stage == ReviewStage.PENDING_HUMAN]

    def create_pipeline(self, pipeline_id: str, stages: list[str] = None) -> Pipeline:
        pipeline = Pipeline(stages)
        self.pipelines[pipeline_id] = pipeline
        return pipeline

    def get_status(self) -> dict:
        return {
            "chains": len(self.chains),
            "review_tasks": len(self.review_tasks),
            "pending_review": len(self.get_pending_tasks()),
            "approved": sum(1 for t in self.review_tasks if t.stage == ReviewStage.APPROVED),
            "rejected": sum(1 for t in self.review_tasks if t.stage == ReviewStage.REJECTED),
            "active_pipelines": len(self.pipelines),
        }
