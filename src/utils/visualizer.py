import time
from typing import Optional


def print_pipeline_header(title: str, width: int = 70):
    print()
    print("=" * width)
    print(f"  {title}")
    print("=" * width)


def print_agent_graph():
    print("""
               UNIVERSAL AI LAYER — FULL COGNITIVE ARCHITECTURE
    ======================================================================

                    +-------+    +---------+    +--------+    +--------+
                    |  AGI  |    | QUANTUM |    |  HPC   |    | NEURAL |
                    | CORE  |<-->| ENGINE  |<-->|CLUSTER |<-->|  BCI   |
                    +-------+    +---------+    +--------+    +--------+
                        |             |             |             |
                        +-------------+-------------+-------------+
                                      |
                                      v
                            +---------+---------+
                            |   PLATFORM INPUT   |
                            | YouTube/IG/FB/etc  |
                            +---------+----------+
                                      |
    +------------------+    +---------+---------+    +------------------+
    | PERSONALIZATION  |<-->|   SPEECH AGENT     |<-->|   COMPLIANCE     |
    | AGENT            |    | (ASR + Lang Detect)|    |   AGENT          |
    +------------------+    +---------+----------+    +------------------+
                                      |
                         +------------+------------+
                         |                         |
                         v                         v
                  +------+------+          +-------+-------+
                  | CONTEXT     |          | TRANSLATION   |
                  | AGENT       |          | AGENT         |
                  +------+------+          +-------+-------+
                         |                         |
                         +-----------+-------------+
                                     |
                                     v
                             +-------+-------+
                             |  EMOTION      |
                             |  AGENT        |
                             +-------+-------+
                                     |
                                     v
                             +-------+-------+
                             |  VOICE CLONE  |
                             |  AGENT        |
                             +-------+-------+
                                     |
                                     v
                             +-------+-------+
                             |  LIP SYNC     |
                             |  AGENT        |
                             +-------+-------+
                                     |
                                     v
                        +-------+---+---+-------+
                        |       |       |       |
                        v       v       v       v
                  +--------+ +-----+ +------+ +------+
                  |STREAM  | |WEB  | |MOBILE| |EDGE  |
                  |AGENT   | |API  | |API   | |MESH  |
                  +--------+ +-----+ +------+ +------+
                        |       |       |       |
                        +-------+-------+-------+
                                    |
                                    v
                  +--------+ +----------+ +----------+
                  |WALL    | |HOLOGRAPH | |METAVERSE |
                  |PROJECT | |IC DISPLAY| |WORLD     |
                  +--------+ +----------+ +----------+

       +----------+  +-------------+  +--------------+
       |NANO TECH |  |SEMICONDUCTOR|  |ROBOTICS EDGE |
       |(sensors) |  |(chip design)|  |(AGENT)       |
       +----------+  +-------------+  +--------------+

    Capabilities: AGI | Quantum | HPC | BCI | Nano | Chip | Hologram | Metaverse
    Pipeline modes: Sequential | Parallel | Compliance-First | AGI-First
    """)


def print_workflow_status(context, elapsed: Optional[float] = None):
    if elapsed is None:
        elapsed = time.time() - context.start_time
    status = context.current_stage.value if context.current_stage else "unknown"
    print(f"  Status: {status}  |  Chunks: {context.chunks_processed}/{context.total_chunks}")
    print(f"  Source: {context.source.value if context.source else 'N/A'}")
    print(f"  Language: {context.language_profile.source_language} -> {context.language_profile.target_language}")
    print(f"  Emotion: {context.emotion.emotion} (V:{context.emotion.valence:.2f} A:{context.emotion.arousal:.2f})")
    print(f"  Voice: {context.voice.speaker_name} |  Lip-sync: {'ON' if context.user_preference.lip_sync_enabled else 'OFF'}")
    print(f"  Compliance: {'PASS' if context.compliance.passed else 'WARN'}")
    print(f"  Elapsed: {elapsed:.2f}s")
    print()


def print_agents_status(supervisor) -> str:
    lines = []
    lines.append(f"\n{'Agent':<22} {'Status':<14} {'Processed':<10} {'Errors':<8}")
    lines.append("-" * 60)
    for role_str, metrics in supervisor.get_report()["agents"].items():
        lines.append(f"{role_str:<22} {metrics['status']:<14} {metrics['total_processed']:<10} {metrics['error_count']:<8}")
    return "\n".join(lines)
