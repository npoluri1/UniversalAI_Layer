import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.models.schemas import (
    AgentMessage, AgentRole, AgentStatus, AgentConfig, PipelineContext,
    PlatformType, UserPreference,
)
from src.agents import (
    SpeechAgent, TranslationAgent, ContextAgent, EmotionAgent,
    VoiceCloneAgent, LipSyncAgent, StreamingAgent, ComplianceAgent,
    PersonalizationAgent, AGIAgent, QuantumAgent, HPCAgent, NeuralAgent, ProjectionAgent,
)
from src.orchestrator.supervisor import AgentSupervisor


def make_config(role: AgentRole, name: str = None) -> AgentConfig:
    return AgentConfig(agent_id=name or f"{role.value}-test", role=role)


def make_message(role: AgentRole, payload: dict = None) -> AgentMessage:
    return AgentMessage(agent_id="test", role=role, status=AgentStatus.COMPLETED,
                        payload=payload or {})


def make_context() -> PipelineContext:
    return PipelineContext(
        source=PlatformType.GENERIC,
        user_preference=UserPreference(native_language="hi"),
    )


def test_speech_agent():
    agent = SpeechAgent(make_config(AgentRole.SPEECH))
    msg = make_message(AgentRole.SPEECH, {"raw_text": "Hello, how are you?", "source_language": "auto"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "transcript" in result.payload


def test_translation_agent():
    agent = TranslationAgent(make_config(AgentRole.TRANSLATION))
    ctx = make_context()
    ctx.language_profile.target_language = "te"
    msg = make_message(AgentRole.TRANSLATION, {"transcript": "Hello world"})
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "translated_text" in result.payload


def test_context_agent():
    agent = ContextAgent(make_config(AgentRole.CONTEXT))
    msg = make_message(AgentRole.CONTEXT, {"transcript": "This is gonna be amazing! piece of cake"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "normalized_text" in result.payload


def test_emotion_agent():
    agent = EmotionAgent(make_config(AgentRole.EMOTION))
    msg = make_message(AgentRole.EMOTION, {"translated_text": "Absolutely amazing! Wonderful fantastic breakthrough! Love it!"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert result.payload["emotion"] in ("happy", "excited", "surprised")


def test_voice_clone_agent():
    agent = VoiceCloneAgent(make_config(AgentRole.VOICE_CLONE))
    msg = make_message(AgentRole.VOICE_CLONE, {
        "translated_text": "Hello in Hindi",
        "emotion": "happy",
        "source_voice": {"voice_id": "v123", "speaker_name": "John"},
    })
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED


def test_lip_sync_agent():
    agent = LipSyncAgent(make_config(AgentRole.LIP_SYNC))
    msg = make_message(AgentRole.LIP_SYNC, {
        "translated_text": "Hello world",
        "audio_segments": [{"text": "Hello", "duration_estimate": 0.3}],
    })
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED


def test_streaming_agent():
    agent = StreamingAgent(make_config(AgentRole.STREAMING))
    msg = make_message(AgentRole.STREAMING, {
        "audio_segments": [{"text": "Hello", "duration_estimate": 0.3}],
        "motion_frames": [{"frame": 1}],
        "timing_data": [{"word": "Hello", "start": 0.0, "end": 0.3}],
    })
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED


def test_compliance_agent():
    agent = ComplianceAgent(make_config(AgentRole.COMPLIANCE))
    msg = make_message(AgentRole.COMPLIANCE, {"transcript": "This is copyrighted content all rights reserved"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert result.payload["copyright_status"] == "review_needed"


def test_personalization_agent():
    agent = PersonalizationAgent(make_config(AgentRole.PERSONALIZATION, "personalize-test"))
    msg = make_message(AgentRole.PERSONALIZATION, {
        "user_id": "test_user",
        "native_language": "te",
        "detected_language": "en",
    })
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert result.payload["native_language"] == "te"


def test_agi_agent():
    agent = AGIAgent(make_config(AgentRole.AGI_ORCHESTRATOR))
    msg = make_message(AgentRole.AGI_ORCHESTRATOR, {"transcript": "Translate this video to Hindi", "user_id": "test"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "meta_cognition" in result.payload
    assert "reasoning" in result.payload
    assert "plan" in result.payload


def test_quantum_agent():
    agent = QuantumAgent(make_config(AgentRole.QUANTUM))
    msg = make_message(AgentRole.QUANTUM, {"transcript": "quantum test"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "qaoa_optimization" in result.payload
    assert "quantum_ml" in result.payload


def test_hpc_agent():
    agent = HPCAgent(make_config(AgentRole.HPC))
    msg = make_message(AgentRole.HPC, {"data_chunks": list(range(32)), "workload": "translate"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "cluster_status" in result.payload


def test_neural_agent():
    agent = NeuralAgent(make_config(AgentRole.NEURAL))
    msg = make_message(AgentRole.NEURAL, {"transcript": "I want to watch this video in my language", "user_id": "test"})
    ctx = make_context()
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "cognitive_state" in result.payload
    assert "thought_embedding" in result.payload


def test_projection_agent():
    agent = ProjectionAgent(make_config(AgentRole.PROJECTION))
    msg = make_message(AgentRole.PROJECTION, {"translated_text": "Hello world in Hindi", "transcript": "Hello world"})
    ctx = make_context()
    ctx.language_profile.target_language = "hi"
    result = agent.process(msg, ctx)
    assert result.status == AgentStatus.COMPLETED
    assert "projection" in result.payload
    assert "holographic" in result.payload
    assert "nanotechnology" in result.payload
    assert "semiconductor" in result.payload
    assert "realtime" in result.payload


def test_supervisor_with_new_agents():
    supervisor = AgentSupervisor()
    report = supervisor.get_report()
    agent_roles = list(report["agents"].keys())
    for role in ["agi_orchestrator", "quantum", "hpc", "neural", "projection"]:
        assert role in agent_roles, f"Missing agent: {role}"
    assert len(agent_roles) >= 14


def test_supervisor_sequential():
    supervisor = AgentSupervisor()
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=test",
        user_preference=UserPreference(native_language="hi"),
    )
    result = supervisor.run_sequential(ctx, "test_user")
    assert result.current_stage.name in ("COMPLETED", "STREAM")


def test_supervisor_agent_chat():
    supervisor = AgentSupervisor()
    results = supervisor.agent_chat("Hello, how are you?", "test_user")
    assert AgentRole.SPEECH.value in results
    assert AgentRole.AGI_ORCHESTRATOR.value in results
    assert AgentRole.QUANTUM.value in results
    assert AgentRole.HPC.value in results
    assert AgentRole.NEURAL.value in results
    assert AgentRole.PROJECTION.value in results
    for name, data in results.items():
        assert data["status"] in ("completed",), f"Agent {name} failed: {data.get('error')}"
