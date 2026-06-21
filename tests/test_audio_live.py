import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.audio import LiveAudioStream, AudioProcessor, AudioChunk, AudioSource


def test_audio_stream_start_stop():
    stream = LiveAudioStream(source=AudioSource.SIMULATED)
    result = stream.start()
    assert result["status"] == "streaming"
    time.sleep(0.3)
    stop = stream.stop()
    assert stop["status"] == "stopped"
    assert stop["chunks_captured"] >= 1


def test_audio_chunk_defaults():
    chunk = AudioChunk(data=b"test", sequence=0)
    assert chunk.sample_rate == 16000
    assert chunk.channels == 1
    assert chunk.sample_width == 2
    assert chunk.duration_s == 0.1


def test_audio_processor():
    proc = AudioProcessor()
    status = proc.get_status()
    assert "stream" in status


def test_audio_processor_chunk():
    proc = AudioProcessor()
    chunk = AudioChunk(data=b"test-data", sequence=5)
    result = proc.process_chunk(chunk, "hi")
    assert result["sequence"] == 5
    assert result["target_language"] == "hi"
    assert result["processed"] is True


def test_audio_processor_live():
    proc = AudioProcessor()
    result = proc.start_live_translation("ta")
    assert result["status"] == "streaming"
    time.sleep(0.3)
    stop = proc.stop_live_translation()
    assert stop["status"] == "stopped"


def test_audio_callback():
    stream = LiveAudioStream(source=AudioSource.SIMULATED)
    received = []
    def cb(chunk):
        received.append(chunk)
    stream.register_callback(cb)
    stream.start()
    time.sleep(0.3)
    stream.stop()
    assert len(received) >= 1


def test_audio_source_enum():
    assert AudioSource.MICROPHONE.value == "microphone"
    assert AudioSource.SIMULATED.value == "simulated"


def test_audio_stream_idempotent_start():
    stream = LiveAudioStream()
    r1 = stream.start()
    assert r1["status"] == "streaming"
    r2 = stream.start()
    assert r2["status"] == "already_streaming"
    stream.stop()
