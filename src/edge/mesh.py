"""
Edge Mesh — Distributed edge computing network, device fleet
management, OTA updates, mesh topology for low-latency processing.
"""

import time
import random
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class EdgeNodeType(Enum):
    GATEWAY = "gateway"
    COMPUTE = "compute"
    STORAGE = "storage"
    SENSOR = "sensor"
    DISPLAY = "display"
    ACCELERATOR = "accelerator"


class MeshTopology(Enum):
    FULL_MESH = "full_mesh"
    PARTIAL_MESH = "partial_mesh"
    STAR = "star"
    TREE = "tree"
    HYBRID = "hybrid"


@dataclass
class EdgeNode:
    node_id: str
    node_type: EdgeNodeType = EdgeNodeType.COMPUTE
    ip_address: str = "192.168.1.100"
    cpu_cores: int = 4
    ram_gb: int = 8
    storage_gb: int = 128
    battery_pct: float = 100.0
    signal_strength: float = 0.9
    is_online: bool = True
    last_heartbeat: float = field(default_factory=time.time)
    region: str = "home"

    def available_resources(self) -> dict:
        return {
            "cpu_cores": self.cpu_cores,
            "ram_gb": self.ram_gb,
            "storage_gb": self.storage_gb,
            "battery": self.battery_pct,
        }


@dataclass
class EdgeTask:
    task_id: str = ""
    description: str = ""
    payload: dict = field(default_factory=dict)
    target_node: str = ""
    priority: int = 0
    deadline_ms: int = 1000
    status: str = "pending"
    result: Optional[dict] = None


class DeviceFleet:
    def __init__(self):
        self.devices: dict = {}

    def register(self, device_id: str, device_type: str, capabilities: list) -> dict:
        self.devices[device_id] = {
            "type": device_type,
            "capabilities": capabilities,
            "registered_at": time.time(),
            "is_active": True,
        }
        return {"registered": True, "device_id": device_id}

    def broadcast(self, message: dict) -> dict:
        delivered = sum(1 for d in self.devices.values() if d["is_active"])
        return {"devices_reached": delivered, "total_devices": len(self.devices)}


class OTAUpdater:
    def __init__(self):
        self.firmware_versions = {}

    def push_update(self, device_id: str, version: str, payload_size_kb: int) -> dict:
        self.firmware_versions[device_id] = version
        return {
            "device": device_id,
            "version": version,
            "size_kb": payload_size_kb,
            "estimated_time_s": payload_size_kb / 100,
            "status": "pushed",
        }


class MeshNetwork:
    def __init__(self, topology: MeshTopology = MeshTopology.PARTIAL_MESH):
        self.topology = topology
        self.nodes: list[EdgeNode] = []

    def add_node(self, node: EdgeNode):
        self.nodes.append(node)

    def find_optimal_node(self, task: EdgeTask) -> Optional[EdgeNode]:
        online = [n for n in self.nodes if n.is_online]
        if not online:
            return None
        return min(online, key=lambda n: n.signal_strength if n.node_type == EdgeNodeType.COMPUTE else 1.0)

    def get_network_status(self) -> dict:
        return {
            "topology": self.topology.value,
            "total_nodes": len(self.nodes),
            "online_nodes": sum(1 for n in self.nodes if n.is_online),
            "avg_signal": sum(n.signal_strength for n in self.nodes) / max(len(self.nodes), 1),
        }


class EdgeMesh:
    def __init__(self):
        self.network = MeshNetwork()
        self.fleet = DeviceFleet()
        self.ota = OTAUpdater()
        self.tasks: list[EdgeTask] = []
        self._init_default()

    def _init_default(self):
        for i in range(8):
            node = EdgeNode(
                node_id=f"edge-{i+1:04d}",
                node_type=random.choice(list(EdgeNodeType)),
                region=random.choice(["home", "office", "factory", "vehicle", "drone"]),
                battery_pct=random.uniform(20, 100),
                signal_strength=random.uniform(0.5, 1.0),
            )
            self.network.add_node(node)

    def deploy_task(self, description: str, payload: dict, priority: int = 0) -> EdgeTask:
        task = EdgeTask(
            task_id=f"et-{int(time.time())}-{random.randint(100, 999)}",
            description=description,
            payload=payload,
            priority=priority,
        )
        node = self.network.find_optimal_node(task)
        if node:
            task.target_node = node.node_id
            task.status = "deployed"
            task.result = {"node": node.node_id, "output": f"Processed: {description}"}
        else:
            task.status = "failed"
        self.tasks.append(task)
        return task

    def process_at_edge(self, video_chunk: bytes, target_language: str) -> dict:
        task = self.deploy_task(
            f"Translate video chunk at edge to {target_language}",
            {"chunk_size": len(video_chunk), "target": target_language},
            priority=1,
        )
        return {
            "task": task.task_id,
            "status": task.status,
            "result": task.result,
            "edge_processed": True,
            "local_inference": True,
            "privacy_preserved": True,
        }

    def get_status(self) -> dict:
        return {
            "network": self.network.get_network_status(),
            "fleet_devices": len(self.fleet.devices),
            "tasks_deployed": len(self.tasks),
            "tasks_succeeded": sum(1 for t in self.tasks if t.status == "deployed"),
        }
