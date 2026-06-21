# UniversalAI_Layer

**Universal Real-Time AI Language Layer** — A multi-agent AI system that
translates video/audio content from any platform into any language in
real-time while preserving the speaker's voice, emotion, and lip sync.

## Architecture

9 specialized AI agents + 1 supervisor orchestrator:

| Agent | Role |
|-------|------|
| Speech | ASR + language detection |
| Context | Slang normalization, idiom detection, entity extraction |
| Translation | Multi-language translation with alternatives |
| Emotion | VAD analysis, prosody adjustment |
| Voice Clone | Voice preservation + TTS synthesis |
| Lip Sync | Viseme generation, motion frame computation |
| Streaming | Real-time packetization, WebSocket delivery |
| Compliance | Copyright/PII detection, platform rule checks |
| Personalization | User preference learning, content recommendations |
| Supervisor | Orchestrates all agents in sequential/parallel modes |

## Quick Start

```bash
# Run full demo
python main.py --mode demo

# Interactive chat
python main.py --mode chat

# Specific pipeline
python main.py --mode pipeline --url "https://youtu.be/..." --platform youtube --target hi

# Run tests
python main.py --mode test
# OR
pytest tests/ -v
```

## Pipeline Modes

- **Sequential** — Agents run one after another (deterministic, traceable)
- **Parallel** — Agents run in dependency groups (faster)
- **Compliance-First** — Checks copyright/PII before processing

## Supported Platforms

YouTube, Instagram Reels, Facebook Videos, Podcasts (RSS), Generic Web

## Supported Languages

English, Hindi, Telugu, Tamil, Kannada, Malayalam, Marathi, Gujarati,
Bengali, Punjabi, Spanish, French, German, Italian, Portuguese, Russian,
Japanese, Korean, Chinese, Arabic, and more.
