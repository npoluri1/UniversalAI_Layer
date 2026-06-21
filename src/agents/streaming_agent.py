import time
import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage, StreamingPacket
from .base import BaseAgent

logger = logging.getLogger(__name__)


class StreamingAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.buffer = []
        self.stream_active = False
        self.packet_count = 0

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            audio_segments = message.payload.get("audio_segments", [])
            video_frames = message.payload.get("motion_frames", [])
            timing = message.payload.get("timing_data", [])
            user_prefs = context.user_preference

            packets = self._packetize(audio_segments, video_frames, timing)
            stream_url = self._prepare_stream(user_prefs)
            latency_estimate = self._estimate_latency(packets)

            self.stream_active = True

            resp = self.build_response(AgentRole.STREAMING, {
                "packets_count": len(packets),
                "stream_url": stream_url,
                "latency_ms": latency_estimate,
                "protocol": "websocket",
                "buffer_size": len(self.buffer),
                "stream_active": self.stream_active,
            })

            context.current_stage = PipelineStage.STREAM
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.STREAMING, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _packetize(self, audio_segments: list, video_frames: list, timing: list) -> list:
        packets = []
        max_len = max(len(audio_segments), len(video_frames), len(timing))
        for i in range(max_len):
            packet = StreamingPacket(
                sequence=i,
                audio_chunk=str(audio_segments[i]).encode() if i < len(audio_segments) else None,
                video_chunk=str(video_frames[i]).encode() if i < len(video_frames) else None,
                timestamp=time.time(),
                is_final=(i == max_len - 1),
            )
            packets.append(packet)
            self.buffer.append(packet)
        return packets

    def _estimate_latency(self, packets: list) -> int:
        base = 200
        per_packet = len(packets) * 5
        return min(base + per_packet, 5000)

    def _prepare_stream(self, prefs) -> str:
        return f"wss://stream.universalai.layer/live/{prefs.user_id}_{int(time.time())}"
