import logging
from ..models.schemas import AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext, PipelineStage
from .base import BaseAgent

logger = logging.getLogger(__name__)


class LipSyncAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.phoneme_map = self._build_phoneme_map()

    def process(self, message: AgentMessage, context: PipelineContext) -> AgentMessage:
        self.before_process(message)
        try:
            translated_text = message.payload.get("translated_text", "")
            audio_segments = message.payload.get("audio_segments", [])
            original_video = message.payload.get("original_video_metadata", {})

            visemes = self._generate_visemes(translated_text)
            timing_data = self._compute_timing(translated_text, audio_segments)
            motion_frames = self._generate_motion_frames(visemes, timing_data)

            context.current_stage = PipelineStage.LIP

            resp = self.build_response(AgentRole.LIP_SYNC, {
                "viseme_sequence": visemes,
                "timing_data": timing_data,
                "motion_frames_count": len(motion_frames),
                "fps": original_video.get("fps", 30),
                "resolution": original_video.get("resolution", "1920x1080"),
                "wav2lip_ready": True,
            })
            self.after_process(resp)
            return resp
        except Exception as e:
            err = self.build_response(AgentRole.LIP_SYNC, {}, AgentStatus.FAILED, str(e))
            self.after_process(err)
            return err

    def _build_phoneme_map(self) -> dict:
        return {
            "A": ["aa", "ae", "ah"], "E": ["eh", "ey", "ee"],
            "I": ["ih", "iy", "ay"], "O": ["ow", "ao", "oy"],
            "U": ["uh", "uw", "aw"], "M": ["m", "b", "p"],
            "F": ["f", "v"], "T": ["th", "dh", "t", "d"],
            "S": ["s", "z", "sh", "zh"], "N": ["n", "ng", "l"],
            "K": ["k", "g", "hh"], "R": ["r", "w", "y"],
            "Sil": ["sil", "sp", ""],
        }

    def _text_to_phonemes(self, text: str) -> list:
        import re
        words = re.findall(r'\w+', text.lower())
        phonemes = []
        for word in words:
            for char in word:
                for viseme, phones in self.phoneme_map.items():
                    if any(p.startswith(char) for p in phones):
                        phonemes.append(viseme)
                        break
                else:
                    phonemes.append("Sil")
            phonemes.append("Sil")
        return phonemes

    def _generate_visemes(self, text: str) -> list:
        phonemes = self._text_to_phonemes(text)
        visemes = []
        for i, p in enumerate(phonemes):
            visemes.append({
                "index": i,
                "viseme": p,
                "mouth_open": 0.2 if p != "Sil" else 0.0,
                "mouth_width": 0.5 if p in ["A", "E", "I", "O", "U"] else 0.3,
                "jaw_drop": 0.4 if p in ["A", "O"] else 0.2,
            })
        return visemes

    def _compute_timing(self, text: str, audio_segments: list) -> list:
        words = text.split()
        total_duration = sum(s.get("duration_estimate", 0.3) for s in audio_segments) or len(words) * 0.3
        per_word = total_duration / max(len(words), 1)
        timing = []
        current_time = 0.0
        for i, word in enumerate(words):
            timing.append({
                "word": word,
                "start": current_time,
                "end": current_time + per_word,
                "duration": per_word,
            })
            current_time += per_word
        return timing

    def _generate_motion_frames(self, visemes: list, timing: list) -> list:
        frames = []
        for i, viseme in enumerate(visemes):
            frames.append({
                "frame_number": i,
                "viseme": viseme["viseme"],
                "mouth_open": viseme["mouth_open"],
                "mouth_width": viseme["mouth_width"],
                "jaw_drop": viseme["jaw_drop"],
            })
        return frames
