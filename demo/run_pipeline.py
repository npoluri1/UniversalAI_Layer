#!/usr/bin/env python3
"""
Demo runner for UniversalAI_Layer.
Runs through all pipeline modes with different platforms.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.orchestrator.supervisor import AgentSupervisor
from src.platforms import YouTubePlatform, InstagramPlatform, FacebookPlatform, PodcastPlatform
from src.models.schemas import PipelineContext, PlatformType, UserPreference
from src.robotics import RoboticsEdgeAgent
from src.utils.visualizer import print_pipeline_header, print_agent_graph, print_workflow_status


def demo_youtube_to_hindi():
    print_pipeline_header("SCENARIO 1: YouTube English -> Hindi")
    platform = YouTubePlatform()
    chunks = platform.fetch_media("https://youtube.com/watch?v=ai-tech-talk")
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=ai-tech-talk",
        user_preference=UserPreference(native_language="hi"),
    )
    ctx.language_profile.target_language = "hi"
    ctx.total_chunks = len(chunks)
    supervisor = AgentSupervisor()
    result = supervisor.run_sequential(ctx)
    print_workflow_status(result)
    return result


def demo_instagram_to_telugu():
    print_pipeline_header("SCENARIO 2: Instagram Reel English -> Telugu")
    platform = InstagramPlatform()
    chunks = platform.fetch_media("https://instagram.com/reel/ai-demo")
    ctx = PipelineContext(
        source=PlatformType.INSTAGRAM,
        source_url="https://instagram.com/reel/ai-demo",
        user_preference=UserPreference(native_language="te"),
    )
    ctx.language_profile.target_language = "te"
    ctx.total_chunks = len(chunks)
    supervisor = AgentSupervisor()
    result = supervisor.run_parallel(ctx)
    print_workflow_status(result)
    return result


def demo_podcast_to_tamil():
    print_pipeline_header("SCENARIO 3: Podcast English -> Tamil")
    platform = PodcastPlatform()
    chunks = platform.fetch_media("https://podcast.example.com/ai-episode")
    ctx = PipelineContext(
        source=PlatformType.PODCAST,
        source_url="https://podcast.example.com/ai-episode",
        user_preference=UserPreference(native_language="ta"),
    )
    ctx.language_profile.target_language = "ta"
    ctx.total_chunks = len(chunks)
    supervisor = AgentSupervisor()
    result = supervisor.run_sequential(ctx)
    print_workflow_status(result)
    return result


def demo_compliance_first():
    print_pipeline_header("SCENARIO 4: Compliance-First Pipeline")
    ctx = PipelineContext(
        source=PlatformType.FACEBOOK,
        source_url="https://facebook.com/watch/live-ai-event",
        user_preference=UserPreference(native_language="es"),
    )
    ctx.language_profile.target_language = "es"
    ctx.total_chunks = 1
    supervisor = AgentSupervisor()
    result = supervisor.run_compliance_first(ctx)
    print_workflow_status(result)
    return result


def demo_robotics_edge():
    print_pipeline_header("SCENARIO 5: Robotics Edge Processing")
    robot = RoboticsEdgeAgent(device_id="edge-001", device_type="jetson-nano")
    robot.connect()
    ctx = PipelineContext(
        source=PlatformType.YOUTUBE,
        source_url="https://youtube.com/watch?v=edge-ai-demo",
        user_preference=UserPreference(native_language="ja"),
    )
    ctx.language_profile.target_language = "ja"
    robot.process_media_on_edge(ctx)
    print(f"Edge processed: {ctx.metadata.get('edge_processed')}")
    print(f"Inference time: {ctx.metadata.get('inference_time_ms')}ms")
    print(f"Robot status: {robot.status_report()}")
    robot.disconnect()
    return ctx


def main():
    print_pipeline_header("UNIVERSAL AI LAYER — COMPREHENSIVE DEMO")
    print_agent_graph()

    demo_youtube_to_hindi()
    demo_instagram_to_telugu()
    demo_podcast_to_tamil()
    demo_compliance_first()
    demo_robotics_edge()

    print_pipeline_header("ALL DEMOS COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()
