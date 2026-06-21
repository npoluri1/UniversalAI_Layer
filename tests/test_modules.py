import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.nano import NanoEngine, NanoBot, NanoBotType, NanoSensor, MolecularAssembler, NanoFabricator
from src.semiconductor import SemiconductorEngine, ChipArchitecture, FabProcess, ThermalSimulator
from src.edge import EdgeMesh, EdgeNode, EdgeNodeType, MeshTopology, EdgeTask
from src.metaverse import MetaverseEngine, VirtualWorld, Avatar
from src.web import WebAPI, MobileAPI, APIGateway, HTTPMethod
from src.web.api import WebSocketHandler
from src.realtime import RealtimeEngine, StreamBuffer, JitterBuffer, LatencyMonitor
from src.holographic import HolographicDisplay, HoloQuality
from src.projection import ProjectionEngine, SurfaceType


def test_nano_engine():
    engine = NanoEngine()
    status = engine.get_status()
    assert status["bots"] >= 1
    assert status["sensors"] >= 1
    assert status["assemblers"] >= 1
    assert status["fabricators"] >= 1


def test_nano_bot():
    bot = NanoBot(bot_id="test-bot", bot_type=NanoBotType.ASSEMBLER, speed_nm_per_s=500)
    result = bot.operate(2.0)
    assert result["bot_id"] == "test-bot"
    assert result["distance_traveled_nm"] == 1000.0
    assert result["battery_remaining"] < 100.0


def test_nano_sensor():
    sensor = NanoSensor(sensor_id="test-sensor")
    det = sensor.detect("virus-protein")
    assert "detected" in det
    assert "concentration_ppm" in det
    scan = sensor.scan_surface(10000)
    assert scan["area_scanned_nm2"] == 10000
    assert scan["points_collected"] > 0


def test_nano_molecular_assembler():
    ma = MolecularAssembler(assembler_id="test-ma", precision=0.95)
    result = ma.assemble("test-design", 500000)
    assert result["molecules_assembled"] == 500000
    assert result["yield_pct"] >= 90.0


def test_nano_fabricator():
    fab = NanoFabricator(fab_id="test-fab")
    result = fab.fabricate("test-chip")
    assert result["defects"] >= 0
    assert result["yield_pct"] > 0


def test_nano_deploy_swarm():
    engine = NanoEngine()
    result = engine.deploy_sensor_swarm(50000)
    assert "swarm_results" in result
    assert "scan" in result


def test_nano_molecular_fabrication():
    engine = NanoEngine()
    result = engine.molecular_fabrication("ai-chip-v2")
    assert "assembly" in result
    assert "fabrication" in result


def test_semiconductor_design_chip():
    engine = SemiconductorEngine()
    chip = engine.design_chip("test-chip", ChipArchitecture.NEUROMORPHIC)
    assert chip.name == "test-chip"
    assert chip.architecture.architecture == ChipArchitecture.NEUROMORPHIC
    assert len(chip.architecture.chiplets) == 4


def test_semiconductor_fabricate_wafer():
    engine = SemiconductorEngine()
    chip = engine.design_chip("fab-test")
    wafer = engine.fabricate_wafer(chip)
    assert wafer.process == FabProcess.N3
    assert len(wafer.dies) > 0
    assert wafer.yield_pct() > 0


def test_semiconductor_thermal():
    sim = ThermalSimulator(tdp_watts=300, die_area_mm2=150)
    result = sim.simulate(100.0)
    assert result["load_pct"] == 100.0
    assert result["power_watts"] == 300.0
    assert result["junction_temp_c"] > 25.0


def test_semiconductor_get_status():
    engine = SemiconductorEngine()
    chip = engine.design_chip("status-test")
    engine.fabricate_wafer(chip)
    engine.run_thermal_simulation(80.0)
    status = engine.get_status()
    assert status["process"] == "3nm"
    assert status["designs"] >= 1
    assert status["wafers_fabricated"] >= 1
    assert status["total_dies"] > 0


def test_edge_mesh_network():
    mesh = EdgeMesh()
    status = mesh.get_status()
    assert status["network"]["total_nodes"] == 8
    assert status["network"]["online_nodes"] <= 8


def test_edge_deploy_task():
    mesh = EdgeMesh()
    task = mesh.deploy_task("translate-chunk", {"size": 1024}, priority=1)
    assert task.status == "deployed"
    assert task.target_node != ""


def test_edge_process_at_edge():
    mesh = EdgeMesh()
    result = mesh.process_at_edge(b"test-video-data", "hi")
    assert result["edge_processed"] is True
    assert result["privacy_preserved"] is True


def test_edge_task_attributes():
    task = EdgeTask(task_id="test-task", description="test", payload={"key": "val"}, priority=5, deadline_ms=500)
    assert task.task_id == "test-task"
    assert task.priority == 5
    assert task.deadline_ms == 500
    assert task.status == "pending"


def test_edge_node():
    node = EdgeNode(node_id="test-node", node_type=EdgeNodeType.ACCELERATOR, cpu_cores=16, ram_gb=64)
    res = node.available_resources()
    assert res["cpu_cores"] == 16
    assert res["ram_gb"] == 64


def test_metaverse_create_avatar():
    mv = MetaverseEngine()
    av = mv.create_avatar("TestUser", "ta")
    assert av.display_name == "TestUser"
    assert av.language == "ta"
    assert av.lip_sync_active is True


def test_metaverse_spatial_anchor():
    mv = MetaverseEngine()
    mv.create_avatar("User1", "en")
    anchor = mv.place_spatial_content("Hello", "hi", VirtualWorld.DECENTRALAND)
    assert anchor.world == VirtualWorld.DECENTRALAND
    assert "x" in anchor.position


def test_metaverse_render():
    mv = MetaverseEngine()
    av = mv.create_avatar("Demo", "en")
    result = mv.render_translated_in_world("Hello world", "fr", av)
    assert result["world"] == "custom"
    assert result["avatar_id"] == av.avatar_id
    assert av.language == "fr"


def test_metaverse_digital_twin():
    mv = MetaverseEngine()
    twin = mv.create_digital_twin("sensor-01")
    assert twin.real_world_entity == "sensor-01"
    sync = twin.synchronize()
    assert sync["twin_id"] == twin.twin_id


def test_metaverse_get_status():
    mv = MetaverseEngine()
    mv.create_avatar("A", "en")
    mv.create_avatar("B", "hi")
    status = mv.get_status()
    assert status["avatars"] == 2
    assert status["active_world"] == VirtualWorld.CUSTOM.value


def test_web_api_gateway_spec():
    api = WebAPI()
    spec = api.gateway.get_spec()
    assert len(spec["endpoints"]) >= 6
    assert "/api/v1/translate" in [e["path"] for e in spec["endpoints"]]


def test_web_api_translate():
    api = WebAPI()
    result = api.translate_rest("Hello world", "en", "hi")
    assert "translated" in result or "error" in result


def test_web_api_rate_limit():
    api = WebAPI()
    results = []
    for i in range(110):
        r = api.translate_rest("test", "en", "hi", client_id="ratelimit-test")
        results.append(r)
    limited = [r for r in results if "error" in r and r["error"] == "rate_limited"]
    assert len(limited) > 0


def test_web_api_gateway_not_found():
    api = WebAPI()
    result = api.gateway.handle_request("/api/v1/nonexistent", "GET")
    assert result["error"] == "not_found"


def test_web_api_graphql():
    api = WebAPI()
    result = api.gateway.graphql.resolve("query { translation { text } }", {"source": "en", "target": "es", "text": "Hello"})
    assert "data" in result


def test_web_api_websocket():
    ws = WebSocketHandler("/ws/test")
    result = ws.on_message({"text": "hello"})
    assert result["type"] == "translation_stream"


def test_mobile_register():
    mobile = MobileAPI()
    result = mobile.register_device("phone-1", "ios", "push-token-abc")
    assert result["registered"] is True
    assert result["device_id"] == "phone-1"


def test_mobile_translate():
    mobile = MobileAPI()
    result = mobile.translate_mobile("Hello", "en", "ta", "phone-1")
    assert result is not None


def test_mobile_get_devices():
    mobile = MobileAPI()
    mobile.register_device("d1", "android")
    mobile.register_device("d2", "ios")
    devices = mobile.get_devices()
    assert len(devices["devices"]) == 2


def test_realtime_engine():
    rt = RealtimeEngine(target_latency_ms=100)
    status = rt.start_stream()
    assert status["status"] == "streaming"
    assert status["target_latency_ms"] == 100
    result = rt.process_packet(0, b"hello", 10.0)
    assert result["sequence"] == 0
    lr = rt.get_latency_report()
    assert lr["target_ms"] == 100
    assert lr["average_ms"] >= 0
    rt.stop_stream()
    assert rt.is_streaming is False


def test_realtime_jitter_buffer():
    jb = JitterBuffer(size_ms=200)
    jb.add_packet(3, b"three")
    jb.add_packet(1, b"one")
    jb.add_packet(2, b"two")
    assert jb.packets_reordered >= 0


def test_realtime_latency_monitor():
    lm = LatencyMonitor(target_ms=500)
    lm.record(10.0)
    lm.record(20.0)
    lm.record(30.0)
    assert lm.average() == 20.0
    assert lm.p99() >= 20.0
    assert lm.peak_ms == 30.0


def test_realtime_stream_buffer():
    sb = StreamBuffer(max_size=5)
    for i in range(10):
        sb.push(f"packet-{i}".encode())
    assert sb.current_size <= 5
    popped = sb.pop()
    assert popped is not None
    sb.clear()
    assert sb.current_size == 0


def test_holographic_display():
    hd = HolographicDisplay("test-holo")
    result = hd.activate()
    assert result["status"] == "active"
    assert result["quality"] == "ultra"
    pres = hd.render_presence(b"", "remote-bob")
    assert pres["rendered"] is True
    assert pres["participant"] == "remote-bob"
    hd.deactivate()
    assert hd.active is False


def test_holographic_translated_presence():
    hd = HolographicDisplay("test-holo-2")
    hd.activate()
    hd.quality = HoloQuality.HIGH
    result = hd.render_translated_presence("Hello in French", "fr")
    assert result["language"] == "fr"
    assert result["holographic_subtitles"] is True
    assert result["lip_sync_3d"] is True


def test_projection_engine():
    pe = ProjectionEngine("test-projector")
    calib = pe.activate()
    assert calib["status"] == "active"
    assert len(calib["calibrations"]) >= 1
    status = pe.get_status()
    assert status["active"] is True
    assert status["surfaces"] >= 1
    pe.deactivate()
    assert pe.active is False


def test_projection_render():
    pe = ProjectionEngine("test-projector-2")
    pe.activate()
    result = pe.render_translated_content("Hello in Tamil", "ta")
    assert result["language"] == "ta"
    assert result["text"] == "Hello in Tamil"
    assert "projection" in result
    assert "overlay" in result


def test_projection_surface_types():
    assert SurfaceType.FLAT_WALL.value == "flat_wall"
    assert SurfaceType.DOME.value == "dome"
    assert SurfaceType.HOLOGRAM.value == "hologram"


def test_projection_ar_overlay():
    pe = ProjectionEngine("test-projector-3")
    pe.activate()
    overlay = pe.add_overlay("subtitle text", x=0.5, y=0.5, content_type="subtitle")
    assert overlay.content_type == "subtitle"
    assert overlay.x_position == 0.5
    assert overlay.y_position == 0.5
