import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.orchestrator.supervisor import AgentSupervisor
from src.platforms import YouTubePlatform, PodcastPlatform
from src.robotics import RoboticsEdgeAgent, RoboticsCommand
from src.models.schemas import PipelineContext, PlatformType, UserPreference
from src.utils.visualizer import print_agents_status


def test_youtube_to_hindi_pipeline():
    platform = YouTubePlatform()
    chunks = platform.fetch_media("https://youtube.com/watch?v=integ-test")
    supervisor = AgentSupervisor()
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=integ-test",
        user_preference=UserPreference(native_language="hi"),
    )
    ctx.language_profile.target_language = "hi"
    ctx.total_chunks = len(chunks)
    result = supervisor.run_sequential(ctx, "integ_user")
    assert result.current_stage is not None
    assert supervisor.pipeline_history


def test_podcast_to_tamil_pipeline():
    platform = PodcastPlatform()
    chunks = platform.fetch_media("https://podcast.example.com/integ-ep")
    supervisor = AgentSupervisor()
    ctx = PipelineContext(
        source=PlatformType.PODCAST,
        source_url="https://podcast.example.com/integ-ep",
        user_preference=UserPreference(native_language="ta"),
    )
    ctx.language_profile.target_language = "ta"
    ctx.total_chunks = len(chunks)
    result = supervisor.run_parallel(ctx, "integ_user2")
    assert result is not None


def test_robotics_edge_integration():
    robot = RoboticsEdgeAgent(device_id="integ-edge", device_type="simulated")
    robot.connect()
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=edge-test",
        user_preference=UserPreference(native_language="ja"),
    )
    ctx.language_profile.target_language = "ja"
    ctx = robot.process_media_on_edge(ctx)
    assert ctx.metadata.get("edge_processed") is True
    report = robot.status_report()
    assert report["device_id"] == "integ-edge"
    robot.disconnect()
    assert robot.connected is False


def test_end_to_end_multi_platform():
    platforms = [YouTubePlatform(), PodcastPlatform()]
    for platform in platforms:
        chunks = platform.fetch_media(f"https://{platform.platform_type.value}.example.com/e2e")
        supervisor = AgentSupervisor()
        ctx = PipelineContext(
            source=platform.platform_type,
            source_url=f"https://{platform.platform_type.value}.example.com/e2e",
            user_preference=UserPreference(native_language="te"),
        )
        ctx.language_profile.target_language = "te"
        ctx.total_chunks = len(chunks)
        result = supervisor.run_sequential(ctx, "e2e_user")
        assert result.current_stage is not None


def test_agents_status_output():
    supervisor = AgentSupervisor()
    output = print_agents_status(supervisor)
    assert "Agent" in output
    assert "speech" in output
