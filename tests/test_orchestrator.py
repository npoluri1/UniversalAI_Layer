import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.orchestrator.supervisor import AgentSupervisor, WorkflowState
from src.models.schemas import PipelineContext, PlatformType, UserPreference


def test_supervisor_initialization():
    supervisor = AgentSupervisor()
    report = supervisor.get_report()
    assert "agents" in report
    assert len(report["agents"]) >= 9


def test_supervisor_sequential_pipeline():
    supervisor = AgentSupervisor()
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=test-ai",
        user_preference=UserPreference(native_language="hi"),
    )
    result = supervisor.run_sequential(ctx, "user1")
    assert result is not None
    assert supervisor.pipeline_history


def test_supervisor_parallel_pipeline():
    supervisor = AgentSupervisor()
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=test-ai",
        user_preference=UserPreference(native_language="te"),
    )
    result = supervisor.run_parallel(ctx, "user2")
    assert result is not None


def test_supervisor_compliance_first():
    supervisor = AgentSupervisor()
    ctx = PipelineContext(
        source=PlatformType.FACEBOOK,
        source_url="https://facebook.com/watch/live",
        user_preference=UserPreference(native_language="es"),
    )
    result = supervisor.run_compliance_first(ctx, "user3")
    assert result is not None


def test_state_to_role():
    role = AgentSupervisor._state_to_role(WorkflowState.SPEECH)
    assert role is not None
    role = AgentSupervisor._state_to_role(WorkflowState.STREAM)
    assert role is not None


def test_workflow_state_enum():
    states = [s.value for s in WorkflowState]
    assert "init" in states
    assert "completed" in states
    assert "failed" in states
    assert len(states) == 11
