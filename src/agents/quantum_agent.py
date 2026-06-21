import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext
from ..quantum import QuantumEngine
from .base import BaseAgent

logger = logging.getLogger(__name__)


class QuantumAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.quantum = QuantumEngine(n_qubits=config.parameters.get("n_qubits", 16))

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            transcript = message.payload.get("transcript", "")
            lang_pair = f"{context.language_profile.source_language}_{context.language_profile.target_language}"

            cost_matrix = [
                [0.1, 0.8, 0.3, 0.9],
                [0.8, 0.2, 0.7, 0.4],
                [0.3, 0.7, 0.1, 0.6],
                [0.9, 0.4, 0.6, 0.3],
            ]
            qaoa_result = self.quantum.optimize_translation_routing(cost_matrix)

            database = [f"lang_pair_{i}" for i in range(20)]
            search_result = self.quantum.quantum_search(database, lang_pair)

            features = [len(transcript) / 100, 0.5, 0.8, 0.3, 0.6, 0.2]
            qml_result = self.quantum.quantum_classify(features)

            qkd_result = self.quantum.generate_quantum_key()

            resp = self.build_response(AgentRole.QUANTUM, {
                "qaoa_optimization": qaoa_result,
                "grover_search": search_result,
                "quantum_ml": qml_result,
                "quantum_key": qkd_result,
                "quantum_status": self.quantum.get_status(),
                "quantum_speedup": search_result.get("speedup_factor", 1.0),
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.QUANTUM, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err
