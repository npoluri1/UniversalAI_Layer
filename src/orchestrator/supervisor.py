import time
import logging
from enum import Enum
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..models.schemas import (
    AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext,
    PipelineStage, PlatformType, UserPreference,
)
from ..agents import (
    BaseAgent, SpeechAgent, TranslationAgent, ContextAgent, EmotionAgent,
    VoiceCloneAgent, LipSyncAgent, StreamingAgent, ComplianceAgent, PersonalizationAgent,
    AGIAgent, QuantumAgent, HPCAgent, NeuralAgent, ProjectionAgent, RoboticsAgent,
)
from ..business import BillingEngine, EnterpriseManager, AnalyticsEngine, WhiteLabelEngine
from ..business.billing import AuditTrail
from ..functional import (
    TranslationMemory, WorkflowEngine, QualityEstimator, ContentModerator,
    NotificationEngine, FileProcessor, BatchEngine,
)
from ..technical import (
    MetricsCollector, StructuredLogger, HealthProbe, metrics,
    DistributedCache, MessageBroker, ResiliencePipeline, APIGateway,
)

logger = logging.getLogger(__name__)


class WorkflowState(Enum):
    INIT = "init"
    INPUT = "input"
    SPEECH = "speech"
    CONTEXT = "context"
    TRANSLATION = "translation"
    EMOTION = "emotion"
    VOICE = "voice"
    LIP = "lip"
    STREAM = "stream"
    COMPLETED = "completed"
    FAILED = "failed"


PIPELINE_ORDER = [
    WorkflowState.SPEECH,
    WorkflowState.CONTEXT,
    WorkflowState.TRANSLATION,
    WorkflowState.EMOTION,
    WorkflowState.VOICE,
    WorkflowState.LIP,
    WorkflowState.STREAM,
]

PARALLEL_GROUPS = [
    [WorkflowState.SPEECH, WorkflowState.CONTEXT],
    [WorkflowState.TRANSLATION, WorkflowState.EMOTION],
    [WorkflowState.VOICE, WorkflowState.LIP],
    [WorkflowState.STREAM],
]


class AgentSupervisor:
    def __init__(self):
        self.agents: dict[AgentRole, BaseAgent] = {}
        self.executor = ThreadPoolExecutor(max_workers=8)
        self.pipeline_history = []
        self._domains: DomainManager = DomainManager()
        self._init_default_agents()

    def _init_default_agents(self):
        defaults = [
            AgentConfig(agent_id="speech-1", role=AgentRole.SPEECH, device="cpu"),
            AgentConfig(agent_id="translation-1", role=AgentRole.TRANSLATION, device="cpu"),
            AgentConfig(agent_id="context-1", role=AgentRole.CONTEXT, device="cpu"),
            AgentConfig(agent_id="emotion-1", role=AgentRole.EMOTION, device="cpu"),
            AgentConfig(agent_id="voice-1", role=AgentRole.VOICE_CLONE, device="cpu"),
            AgentConfig(agent_id="lip-1", role=AgentRole.LIP_SYNC, device="cpu"),
            AgentConfig(agent_id="stream-1", role=AgentRole.STREAMING, device="cpu"),
            AgentConfig(agent_id="compliance-1", role=AgentRole.COMPLIANCE, device="cpu"),
            AgentConfig(agent_id="personalize-1", role=AgentRole.PERSONALIZATION, device="cpu"),
            AgentConfig(agent_id="agi-1", role=AgentRole.AGI_ORCHESTRATOR, device="cpu"),
            AgentConfig(agent_id="quantum-1", role=AgentRole.QUANTUM, device="cpu", parameters={"n_qubits": 16}),
            AgentConfig(agent_id="hpc-1", role=AgentRole.HPC, device="cpu"),
            AgentConfig(agent_id="neural-1", role=AgentRole.NEURAL, device="cpu"),
            AgentConfig(agent_id="projection-1", role=AgentRole.PROJECTION, device="cpu"),
            AgentConfig(agent_id="robotics-1", role=AgentRole.ROBOTICS, device="cpu", parameters={"device_id": "edge-robot-1", "device_type": "simulated"}),
        ]
        registry = {
            AgentRole.SPEECH: SpeechAgent,
            AgentRole.TRANSLATION: TranslationAgent,
            AgentRole.CONTEXT: ContextAgent,
            AgentRole.EMOTION: EmotionAgent,
            AgentRole.VOICE_CLONE: VoiceCloneAgent,
            AgentRole.LIP_SYNC: LipSyncAgent,
            AgentRole.STREAMING: StreamingAgent,
            AgentRole.COMPLIANCE: ComplianceAgent,
            AgentRole.PERSONALIZATION: PersonalizationAgent,
            AgentRole.AGI_ORCHESTRATOR: AGIAgent,
            AgentRole.QUANTUM: QuantumAgent,
            AgentRole.HPC: HPCAgent,
            AgentRole.NEURAL: NeuralAgent,
            AgentRole.PROJECTION: ProjectionAgent,
            AgentRole.ROBOTICS: RoboticsAgent,
        }
        for cfg in defaults:
            cls = registry[cfg.role]
            self.agents[cfg.role] = cls(cfg)

    def register_agent(self, agent: BaseAgent):
        self.agents[agent.config.role] = agent

    def get_agent(self, role: AgentRole) -> Optional[BaseAgent]:
        return self.agents.get(role)

    def run_sequential(self, context: PipelineContext, user_id: str = "default") -> PipelineContext:
        logger.info(f"=== Starting sequential pipeline [{context.pipeline_id[:8]}] ===")
        context.start_time = time.time()

        if context.source is None:
            context.source = PlatformType.GENERIC

        msg = AgentMessage(
            agent_id="supervisor",
            role=AgentRole.SUPERVISOR,
            status=AgentStatus.COMPLETED,
            payload={"user_id": user_id},
        )

        for state in PIPELINE_ORDER:
            role = self._state_to_role(state)
            agent = self.agents.get(role)
            if not agent:
                logger.warning(f"No agent for role {role}, skipping {state.value}")
                continue

            context.current_stage = PipelineStage(state.value)
            msg = agent.process(msg, context)
            if msg.status == AgentStatus.FAILED:
                logger.error(f"Pipeline failed at stage {state.value}: {msg.error}")
                context.metadata["failure_stage"] = state.value
                context.metadata["failure_reason"] = msg.error
                return context

            self.pipeline_history.append({
                "stage": state.value,
                "agent": role.value,
                "time": time.time(),
                "status": msg.status.value,
            })

        context.current_stage = PipelineStage.COMPLETED
        elapsed = time.time() - context.start_time
        logger.info(f"=== Pipeline completed in {elapsed:.2f}s ===")
        context.metadata["total_time"] = elapsed
        return context

    def run_parallel(self, context: PipelineContext, user_id: str = "default") -> PipelineContext:
        logger.info(f"=== Starting parallel pipeline [{context.pipeline_id[:8]}] ===")
        context.start_time = time.time()

        if context.source is None:
            context.source = PlatformType.GENERIC

        msg = AgentMessage(
            agent_id="supervisor",
            role=AgentRole.SUPERVISOR,
            status=AgentStatus.COMPLETED,
            payload={"user_id": user_id},
        )

        for group in PARALLEL_GROUPS:
            futures = {}
            for state in group:
                role = self._state_to_role(state)
                agent = self.agents.get(role)
                if not agent:
                    continue

                context.current_stage = PipelineStage(state.value)
                future = self.executor.submit(agent.process, msg, PipelineContext(
                    source=context.source,
                    source_url=context.source_url,
                    user_preference=context.user_preference,
                    language_profile=context.language_profile,
                    emotion=context.emotion,
                    voice=context.voice,
                    compliance=context.compliance,
                ))
                futures[future] = state

            for future in as_completed(futures):
                state = futures[future]
                try:
                    result = future.result()
                    if result.status == AgentStatus.FAILED:
                        logger.warning(f"Parallel stage {state.value} warning: {result.error}")
                    self.pipeline_history.append({
                        "stage": state.value,
                        "time": time.time(),
                        "status": result.status.value,
                    })
                except Exception as e:
                    logger.error(f"Parallel stage {state.value} exception: {e}")

        context.current_stage = PipelineStage.COMPLETED
        elapsed = time.time() - context.start_time
        logger.info(f"=== Parallel pipeline completed in {elapsed:.2f}s ===")
        context.metadata["total_time"] = elapsed
        return context

    def run_compliance_first(self, context: PipelineContext, user_id: str = "default") -> PipelineContext:
        logger.info(f"=== Compliance-first pipeline [{context.pipeline_id[:8]}] ===")
        context.start_time = time.time()

        msg = AgentMessage(
            agent_id="supervisor",
            role=AgentRole.SUPERVISOR,
            status=AgentStatus.COMPLETED,
            payload={"user_id": user_id},
        )

        compliance_agent = self.agents.get(AgentRole.COMPLIANCE)
        if compliance_agent:
            compliance_agent.process(msg, context)
            if not context.compliance.passed:
                logger.warning(f"Compliance check failed: {context.compliance.warnings}")
                context.metadata["blocked_by_compliance"] = True
                context.metadata["compliance_warnings"] = context.compliance.warnings
                context.current_stage = PipelineStage.COMPLETED
                return context

        return self.run_sequential(context, user_id)

    def get_report(self) -> dict:
        return {
            "agents": {r.value: a.get_metrics() for r, a in self.agents.items()},
            "pipeline_history": self.pipeline_history[-50:],
            "total_pipelines": len([h for h in self.pipeline_history if h["stage"] == "completed"]),
            "domains": self.get_domain_status(),
        }

    def agent_chat(self, user_message: str, user_id: str = "default") -> dict:
        ctx = PipelineContext(
            source=PlatformType.GENERIC,
            source_url="chat://user-input",
        )
        msg = AgentMessage(
            agent_id="supervisor",
            role=AgentRole.SUPERVISOR,
            status=AgentStatus.COMPLETED,
            payload={"user_id": user_id, "raw_text": user_message, "source_language": "auto"},
        )

        results = {}
        for role in [AgentRole.PERSONALIZATION, AgentRole.SPEECH, AgentRole.CONTEXT,
                     AgentRole.TRANSLATION, AgentRole.EMOTION, AgentRole.VOICE_CLONE,
                     AgentRole.LIP_SYNC, AgentRole.STREAMING, AgentRole.COMPLIANCE,
                     AgentRole.AGI_ORCHESTRATOR, AgentRole.QUANTUM, AgentRole.HPC,
                     AgentRole.NEURAL, AgentRole.PROJECTION, AgentRole.ROBOTICS]:
            agent = self.agents.get(role)
            if agent:
                result = agent.process(msg, ctx)
                results[role.value] = {
                    "status": result.status.value,
                    "payload": {k: v for k, v in result.payload.items()
                                if not isinstance(v, (bytes, list)) or len(str(v)) < 500},
                    "error": result.error,
                }
        return results

    @staticmethod
    def _state_to_role(state: WorkflowState) -> AgentRole:
        mapping = {
            WorkflowState.SPEECH: AgentRole.SPEECH,
            WorkflowState.CONTEXT: AgentRole.CONTEXT,
            WorkflowState.TRANSLATION: AgentRole.TRANSLATION,
            WorkflowState.EMOTION: AgentRole.EMOTION,
            WorkflowState.VOICE: AgentRole.VOICE_CLONE,
            WorkflowState.LIP: AgentRole.LIP_SYNC,
            WorkflowState.STREAM: AgentRole.STREAMING,
        }
        return mapping.get(state, AgentRole.SPEECH)

    def get_domain_status(self) -> dict:
        domains = getattr(self, '_domains', None)
        if not domains:
            return {}
        return {
            "business": domains.billing.get_status(),
            "enterprise": domains.enterprise.get_status(),
            "analytics": domains.analytics.get_status(),
            "whitelabel": domains.whitelabel.get_status(),
            "translation_memory": domains.tm.get_stats(),
            "workflow": domains.workflow.get_status(),
            "quality": domains.quality.get_status(),
            "moderation": domains.moderation.get_status(),
            "notifications": domains.notifications.get_status(),
            "batch": domains.batch.get_status(),
            "metrics": domains.metrics.snapshot(),
            "cache": domains.cache.get_status(),
            "messaging": domains.messaging.get_status(),
            "resilience": domains.resilience.get_status(),
            "api_gateway": domains.apigw.get_status(),
        }


class DomainManager:
    def __init__(self):
        self.billing = BillingEngine()
        self.enterprise = EnterpriseManager()
        self.analytics = AnalyticsEngine()
        self.whitelabel = WhiteLabelEngine()
        self.audit = AuditTrail()
        self.tm = TranslationMemory()
        self.workflow = WorkflowEngine()
        self.quality = QualityEstimator()
        self.moderation = ContentModerator()
        self.notifications = NotificationEngine()
        self.file_processor = FileProcessor()
        self.batch = BatchEngine()
        self.cache = DistributedCache()
        self.cache.add_layer("default", max_size=1000, ttl=300)
        self.cache.add_layer("hot", max_size=500, ttl=60)
        self.messaging = MessageBroker()
        self.resilience = ResiliencePipeline("universal-ai")
        self.apigw = APIGateway()
        self.metrics = MetricsCollector()
        self.logger = StructuredLogger()
        self.health = HealthProbe()

    def get_full_status(self) -> dict:
        return {k: v.get_status() if hasattr(v, 'get_status') else str(v)
                for k, v in self.__dict__.items() if not k.startswith('_')}
