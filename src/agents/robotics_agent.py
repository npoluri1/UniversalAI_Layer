import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext
from ..robotics import RoboticsEdgeAgent, RoboticsCommand
from .base import BaseAgent

logger = logging.getLogger(__name__)


class RoboticsAgent(BaseAgent):
    """Robotics Agent — integrates edge robotics into the multi-agent AI pipeline."""

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.robot = RoboticsEdgeAgent(
            device_id=config.parameters.get("device_id", f"robot-{config.agent_id}"),
            device_type=config.parameters.get("device_type", "simulated"),
        )

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            self.robot.connect()

            transcript = message.payload.get("transcript", "")
            translated_text = message.payload.get("translated_text", "")
            target_lang = context.language_profile.target_language

            battery = self.robot.execute_command(RoboticsCommand.BATTERY_CHECK)
            edge_result = self._process_on_edge(transcript or translated_text, target_lang)

            speech_result = self.robot.execute_command(RoboticsCommand.SYNTHESIZE_SPEECH, {
                "text": translated_text or transcript,
            })

            self.robot.disconnect()

            resp = self.build_response(AgentRole.ROBOTICS, {
                "device_id": self.robot.device_id,
                "device_type": self.robot.device_type,
                "battery_level": battery.get("battery", 0),
                "estimated_runtime_min": battery.get("estimated_runtime_min", 0),
                "edge_processing": edge_result,
                "speech_synthesis": speech_result,
                "connected": True,
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.ROBOTICS, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _process_on_edge(self, text: str, target_lang: str) -> dict:
        sync = self.robot.execute_command(RoboticsCommand.SYNC_MODEL, {"model": "translation-model"})
        inference = self.robot.execute_command(RoboticsCommand.EXECUTE_ON_EDGE, {
            "model": "translation-model",
            "input": text,
        })
        return {
            "model_synced": sync.get("status") == "ok",
            "inference_time_ms": inference.get("inference_time_ms", 0),
            "edge_processed": True,
            "privacy_preserved": True,
            "target_language": target_lang,
        }
