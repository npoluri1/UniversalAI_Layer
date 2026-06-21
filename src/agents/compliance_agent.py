import re
import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, ComplianceReport
from .base import BaseAgent

logger = logging.getLogger(__name__)


class ComplianceAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.copyright_keywords = [
            "copyright", "all rights reserved", "patented", "trademark",
            "confidential", "proprietary", "NDA", "embargo",
        ]
        self.pii_patterns = [
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b',
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
        ]

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            transcript = message.payload.get("transcript", "")
            platform = context.source.value if context.source else "generic"
            metadata = message.payload.get("metadata", {})

            copyright_risk = self._check_copyright(transcript, metadata)
            pii_found = self._detect_pii(transcript)
            platform_rules = self._check_platform_rules(platform)
            warnings = self._generate_warnings(copyright_risk, pii_found, platform_rules)

            report = ComplianceReport(
                passed=len(warnings) == 0,
                platform_rules=platform_rules,
                copyright_status="review_needed" if copyright_risk else "clear",
                warnings=warnings,
            )
            context.compliance = report

            resp = self.build_response(AgentRole.COMPLIANCE, {
                "passed": report.passed,
                "copyright_status": report.copyright_status,
                "copyright_risk": copyright_risk,
                "pii_detected": len(pii_found) > 0,
                "pii_count": len(pii_found),
                "platform_rules": platform_rules,
                "warnings": warnings,
                "recommendations": self._recommendations(warnings),
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.COMPLIANCE, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _check_copyright(self, text: str, metadata: dict) -> bool:
        lower = text.lower()
        for kw in self.copyright_keywords:
            if kw in lower:
                return True
        return False

    def _detect_pii(self, text: str) -> list:
        found = []
        for pattern in self.pii_patterns:
            matches = re.findall(pattern, text)
            found.extend(matches)
        return found

    def _check_platform_rules(self, platform: str) -> dict:
        rules = {
            "youtube": {
                "api_allowed": True,
                "content_id_required": True,
                "monetization_allowed": False,
                "max_duration_minutes": 120,
            },
            "instagram": {
                "api_allowed": True,
                "content_id_required": False,
                "max_duration_seconds": 90,
                "reels_only": True,
            },
            "facebook": {
                "api_allowed": True,
                "content_id_required": True,
                "max_duration_minutes": 240,
            },
            "generic": {
                "api_allowed": True,
                "content_id_required": False,
                "max_duration_minutes": 999,
            },
        }
        return rules.get(platform, rules["generic"])

    def _generate_warnings(self, copyright_risk: bool, pii: list, rules: dict) -> list:
        warnings = []
        if copyright_risk:
            warnings.append("Copyrighted content detected - review required before redistribution")
        if pii:
            warnings.append(f"Found {len(pii)} PII entities - masking recommended")
        if not rules.get("api_allowed", True):
            warnings.append("Platform API restrictions may apply")
        return warnings

    def _recommendations(self, warnings: list) -> list:
        recs = []
        for w in warnings:
            if "copyright" in w.lower():
                recs.append("Obtain content creator permission or use CC-licensed content")
            elif "pii" in w.lower():
                recs.append("Apply PII redaction before streaming")
            elif "api" in w.lower():
                recs.append("Use unofficial fallback or request API access")
        return recs
