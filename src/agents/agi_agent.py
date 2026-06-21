import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage
from ..agi import AGICore, ThoughtType
from .base import BaseAgent

logger = logging.getLogger(__name__)


class AGIAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.agi = AGICore(agent_id=config.agent_id)

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            input_text = message.payload.get("transcript", "") or message.payload.get("translated_text", "")
            user_id = message.payload.get("user_id", "default")

            perception = self.agi.perceive({"content": input_text, "user_id": user_id})
            reasoning = self.agi.reason(perception, {"task": "translation"})
            plan = self.agi.plan(f"Translate and deliver content optimally for {user_id}")

            self.agi.set_goal(f"Provide best translation experience for {user_id}")

            meta = self.agi.meta_cognition()
            beliefs = self.agi.query_belief("translation")

            resp = self.build_response(AgentRole.AGI_ORCHESTRATOR, {
                "perception": {"content": perception.content[:100], "confidence": perception.confidence},
                "reasoning": {"conclusions": reasoning.conclusions, "confidence": reasoning.confidence},
                "plan": {"goal": plan.goal, "steps": plan.steps, "success_prob": plan.probability_of_success},
                "meta_cognition": meta,
                "relevant_beliefs": beliefs,
                "consciousness_level": self.agi.consciousness_level,
                "curiosity_drive": self.agi.curiosity_drive,
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.AGI_ORCHESTRATOR, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err
