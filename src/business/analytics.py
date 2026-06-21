import time
import math
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class UsageReport:
    period_start: float = field(default_factory=time.time)
    period_end: float = 0.0
    total_translations: int = 0
    total_audio_minutes: float = 0.0
    total_api_calls: int = 0
    active_users: int = 0
    languages_used: list = field(default_factory=list)
    popular_language_pairs: list = field(default_factory=list)
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0
    total_storage_gb: float = 0.0
    cost_per_translation: float = 0.0

    def summary(self) -> dict:
        return {
            "period": f"{time.ctime(self.period_start)} - {time.ctime(self.period_end)}",
            "translations": self.total_translations,
            "audio_minutes": round(self.audio_minutes, 1),
            "api_calls": self.total_api_calls,
            "active_users": self.active_users,
            "languages": len(self.languages_used),
            "top_pairs": self.popular_language_pairs[:5],
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "error_rate": f"{self.error_rate*100:.2f}%",
            "cost_per_translation": f"${self.cost_per_translation:.4f}",
        }


class CostAnalysis:
    def __init__(self):
        self.cost_per_api_call = 0.0001
        self.cost_per_audio_minute = 0.005
        self.cost_per_storage_gb = 0.10
        self.compute_cost_per_hour = 0.50

    def estimate(self, api_calls: int = 0, audio_minutes: float = 0, storage_gb: float = 0, compute_hours: float = 0) -> dict:
        total = (api_calls * self.cost_per_api_call + audio_minutes * self.cost_per_audio_minute
                 + storage_gb * self.cost_per_storage_gb + compute_hours * self.compute_cost_per_hour)
        return {
            "api_calls": round(api_calls * self.cost_per_api_call, 4),
            "audio": round(audio_minutes * self.cost_per_audio_minute, 4),
            "storage": round(storage_gb * self.cost_per_storage_gb, 4),
            "compute": round(compute_hours * self.compute_cost_per_hour, 4),
            "total": round(total, 4),
        }


class ROICalculator:
    def __init__(self):
        self.labor_cost_per_hour = 50.0
        self.translation_speed_human_wph = 300
        self.translation_speed_ai_wph = 10000

    def calculate(self, words_translated: int, time_saved_hours: float = None) -> dict:
        if time_saved_hours is None:
            human_hours = words_translated / self.translation_speed_human_wph
            ai_hours = words_translated / self.translation_speed_ai_wph
            time_saved_hours = human_hours - ai_hours
        labor_saved = time_saved_hours * self.labor_cost_per_hour
        return {
            "words_translated": words_translated,
            "time_saved_hours": round(time_saved_hours, 2),
            "labor_cost_saved": round(labor_saved, 2),
            "roi_multiplier": round(labor_saved / max(ai_hours * 0.50, 0.01), 2),
            "efficiency_gain_pct": round((1 - ai_hours / max(human_hours, 0.01)) * 100, 1),
        }


class AnalyticsEngine:
    def __init__(self):
        self.reports: list[UsageReport] = []
        self.cost = CostAnalysis()
        self.roi = ROICalculator()

    def generate_report(self, translations: list, period_days: int = 30) -> UsageReport:
        total = len(translations)
        report = UsageReport(
            period_end=time.time(),
            period_start=time.time() - period_days * 86400,
            total_translations=total,
        )
        self.reports.append(report)
        return report

    def cost_analysis(self, api_calls: int = 0, audio_minutes: float = 0, storage_gb: float = 0, compute_hours: float = 0) -> dict:
        return self.cost.estimate(api_calls, audio_minutes, storage_gb, compute_hours)

    def roi_analysis(self, words_translated: int) -> dict:
        return self.roi.calculate(words_translated)

    def get_status(self) -> dict:
        return {"reports_generated": len(self.reports), "cost_model": "pay_as_you_go"}
