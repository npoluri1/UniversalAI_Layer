import time
import uuid
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class JobStatus(Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TranslationItem:
    item_id: str = field(default_factory=lambda: f"item-{uuid.uuid4().hex[:8]}")
    source_text: str = ""
    source_lang: str = ""
    target_lang: str = ""
    result: str = ""
    status: JobStatus = JobStatus.QUEUED
    error: str = ""
    processing_time_ms: float = 0.0


@dataclass
class TranslationJob:
    job_id: str = field(default_factory=lambda: f"job-{uuid.uuid4().hex[:8]}")
    name: str = ""
    items: list = field(default_factory=list)
    status: JobStatus = JobStatus.QUEUED
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    progress: float = 0.0
    total_items: int = 0
    completed_items: int = 0
    failed_items: int = 0
    metadata: dict = field(default_factory=dict)

    def add_item(self, text: str, source_lang: str, target_lang: str) -> TranslationItem:
        item = TranslationItem(source_text=text, source_lang=source_lang, target_lang=target_lang)
        self.items.append(item)
        self.total_items = len(self.items)
        return item

    def update_progress(self):
        total = len(self.items)
        if total == 0:
            self.progress = 100.0
            return
        done = sum(1 for i in self.items if i.status in (JobStatus.COMPLETED, JobStatus.FAILED))
        self.completed_items = sum(1 for i in self.items if i.status == JobStatus.COMPLETED)
        self.failed_items = sum(1 for i in self.items if i.status == JobStatus.FAILED)
        self.progress = (done / total) * 100

    def summary(self) -> dict:
        return {
            "job_id": self.job_id,
            "name": self.name,
            "status": self.status.value,
            "progress": round(self.progress, 1),
            "total": self.total_items,
            "completed": self.completed_items,
            "failed": self.failed_items,
        }


class JobQueue:
    def __init__(self):
        self.jobs: list[TranslationJob] = []
        self.max_concurrent = 3

    def enqueue(self, job: TranslationJob):
        self.jobs.append(job)

    def dequeue(self) -> Optional[TranslationJob]:
        for job in self.jobs:
            if job.status == JobStatus.QUEUED:
                job.status = JobStatus.PROCESSING
                return job
        return None

    def cancel(self, job_id: str):
        for job in self.jobs:
            if job.job_id == job_id and job.status in (JobStatus.QUEUED, JobStatus.PROCESSING):
                job.status = JobStatus.CANCELLED
                return True
        return False

    def get_status(self) -> dict:
        return {
            "total": len(self.jobs),
            "queued": sum(1 for j in self.jobs if j.status == JobStatus.QUEUED),
            "processing": sum(1 for j in self.jobs if j.status == JobStatus.PROCESSING),
            "completed": sum(1 for j in self.jobs if j.status == JobStatus.COMPLETED),
            "failed": sum(1 for j in self.jobs if j.status == JobStatus.FAILED),
            "cancelled": sum(1 for j in self.jobs if j.status == JobStatus.CANCELLED),
        }


class BatchEngine:
    def __init__(self, translate_fn: Optional[Callable] = None):
        self.queue = JobQueue()
        self.translate_fn = translate_fn or self._default_translate
        self.results: list = []

    def _default_translate(self, text: str, source: str, target: str) -> str:
        return f"[{source}->{target}] {text}"

    def create_job(self, name: str, items: list[dict] = None) -> TranslationJob:
        job = TranslationJob(name=name)
        if items:
            for item in items:
                job.add_item(item.get("text", ""), item.get("source_lang", "en"), item.get("target_lang", "es"))
        self.queue.enqueue(job)
        return job

    def process_all(self, parallel: bool = True) -> list[TranslationJob]:
        processed = []
        for job in self.queue.jobs:
            if job.status != JobStatus.PROCESSING:
                job.status = JobStatus.PROCESSING
        active = [j for j in self.queue.jobs if j.status == JobStatus.PROCESSING]
        for job in active:
            for item in job.items:
                if item.status == JobStatus.QUEUED:
                    item.status = JobStatus.PROCESSING
                    try:
                        start = time.time()
                        result = self.translate_fn(item.source_text, item.source_lang, item.target_lang)
                        item.result = result
                        item.processing_time_ms = (time.time() - start) * 1000
                        item.status = JobStatus.COMPLETED
                    except Exception as e:
                        item.status = JobStatus.FAILED
                        item.error = str(e)
                        logger.error(f"Batch item {item.item_id} failed: {e}")
            job.status = JobStatus.COMPLETED
            job.completed_at = time.time()
            job.update_progress()
            processed.append(job)
        return processed

    def get_status(self) -> dict:
        return self.queue.get_status()
