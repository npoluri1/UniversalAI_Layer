import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext
from ..bci import BCICore
from ..neural import NeuralProcessor
from .base import BaseAgent

logger = logging.getLogger(__name__)


class NeuralAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.bci = BCICore(device_id=f"bci-{config.agent_id}")
        self.neural = NeuralProcessor()

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            input_text = message.payload.get("transcript", "")
            message.payload.get("user_id", "default")

            bci_connect = self.bci.connect()
            neural_signal = self.bci.read_signal()
            intent = self.bci.detect_intent()
            cognitive = self.bci.detect_cognitive_state()
            thought_text = self.bci.thought_to_text(neural_signal)
            neuro_fb = self.bci.neurofeedback(cognitive)

            embedding = self.neural.process_thought(input_text or thought_text)
            plasticity = self.neural.plasticity.get_plasticity_status()

            self.bci.disconnect()

            resp = self.build_response(AgentRole.NEURAL, {
                "bci_connection": bci_connect,
                "neural_signal": neural_signal.decode(),
                "detected_intent": intent.value if intent else None,
                "cognitive_state": cognitive.value,
                "thought_text": thought_text,
                "neurofeedback": {
                    "target": neuro_fb.target_state.value,
                    "current": neuro_fb.current_state.value,
                    "progress": neuro_fb.progress,
                    "recommendation": neuro_fb.recommendation,
                },
                "thought_embedding": {
                    "emotional_valence": embedding.emotional_valence,
                    "semantic_density": embedding.semantic_density,
                    "novelty": embedding.novelty,
                },
                "neural_plasticity": plasticity,
                "neural_processor": self.neural.get_status(),
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.NEURAL, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err
