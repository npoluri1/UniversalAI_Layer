"""
HPC / Supercomputer Module — Distributed computing cluster,
GPU acceleration, load balancing, fault tolerance.
"""

import time
import random
import hashlib
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class NodeRole(Enum):
    MASTER = "master"
    WORKER = "worker"
    GPU_NODE = "gpu_node"
    STORAGE = "storage"
    NETWORK = "network"


class ClusterTopology(Enum):
    STAR = "star"
    RING = "ring"
    MESH = "mesh"
    TORUS = "torus"
    HYPERCUBE = "hypercube"
    TREE = "tree"


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class ComputeNode:
    node_id: str
    role: NodeRole = NodeRole.WORKER
    cpu_cores: int = 16
    ram_gb: int = 64
    gpu_count: int = 0
    gpu_memory_gb: int = 0
    bandwidth_gbps: float = 100.0
    load: float = 0.0
    is_healthy: bool = True
    region: str = "us-east"

    def available_resources(self) -> dict:
        return {
            "cpu_free": self.cpu_cores * (1 - self.load),
            "ram_free_gb": self.ram_gb * (1 - self.load),
            "gpu_free": max(0, self.gpu_count - int(self.load * self.gpu_count)),
        }


@dataclass
class DistributedTask:
    task_id: str = field(default_factory=lambda: hashlib.md5(str(time.time()).encode()).hexdigest()[:12])
    name: str = ""
    payload: dict = field(default_factory=dict)
    priority: int = 0
    status: TaskStatus = TaskStatus.PENDING
    assigned_node: Optional[str] = None
    result: Optional[dict] = None
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    retries: int = 0
    max_retries: int = 3
    estimated_flops: float = 1e12


@dataclass
class GPUAccelerator:
    device_id: str
    model: str = "A100"
    memory_gb: int = 80
    cores: int = 6912
    tensor_cores: int = 432
    fp16_tflops: float = 312.0
    fp32_tflops: float = 156.0
    temperature: float = 65.0
    utilization: float = 0.0


class LoadBalancer:
    def __init__(self, strategy: str = "least_loaded"):
        self.strategy = strategy

    def select_node(self, nodes: list[ComputeNode], task: DistributedTask) -> Optional[ComputeNode]:
        healthy = [n for n in nodes if n.is_healthy]
        if not healthy:
            return None

        if self.strategy == "least_loaded":
            return min(healthy, key=lambda n: n.load)
        elif self.strategy == "round_robin":
            idx = hash(task.task_id) % len(healthy)
            return healthy[idx]
        elif self.strategy == "gpu_preferred":
            gpu_nodes = [n for n in healthy if n.gpu_count > 0]
            return max(gpu_nodes or healthy, key=lambda n: n.gpu_count)
        return healthy[0]


class FaultTolerantScheduler:
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries

    def schedule(self, task: DistributedTask, nodes: list[ComputeNode]) -> Optional[str]:
        for attempt in range(self.max_retries):
            healthy = [n for n in nodes if n.is_healthy]
            if not healthy:
                logger.warning(f"No healthy nodes for task {task.task_id}, attempt {attempt + 1}")
                time.sleep(0.1 * (attempt + 1))
                continue
            selected = random.choice(healthy)
            task.assigned_node = selected.node_id
            task.status = TaskStatus.RUNNING
            task.retries = attempt
            return selected.node_id
        task.status = TaskStatus.FAILED
        return None


class HPCEngine:
    def __init__(self, cluster_name: str = "universal-hpc-1"):
        self.cluster_name = cluster_name
        self.nodes: list[ComputeNode] = []
        self.tasks: list[DistributedTask] = []
        self.gpu_accelerators: list[GPUAccelerator] = []
        self.load_balancer = LoadBalancer(strategy="least_loaded")
        self.scheduler = FaultTolerantScheduler()
        self.executor = ThreadPoolExecutor(max_workers=32)
        self.topology = ClusterTopology.MESH
        self.total_flops = 0.0
        self._init_default_cluster()

    def _init_default_cluster(self):
        regions = ["us-east", "us-west", "eu-west", "ap-south", "ap-east"]
        for i in range(16):
            region = regions[i % len(regions)]
            node = ComputeNode(
                node_id=f"node-{i:04d}",
                role=NodeRole.WORKER if i > 1 else NodeRole.MASTER,
                cpu_cores=random.choice([32, 64, 128]),
                ram_gb=random.choice([128, 256, 512, 1024]),
                gpu_count=random.choice([0, 4, 8]) if i > 2 else 0,
                gpu_memory_gb=80 if i > 2 else 0,
                region=region,
            )
            self.nodes.append(node)

        for i in range(4):
            self.gpu_accelerators.append(GPUAccelerator(
                device_id=f"gpu-{i:04d}",
                model=random.choice(["A100", "H100", "B200"]),
            ))

        self.total_flops = sum(
            n.cpu_cores * 2e9 + n.gpu_count * 156e12
            for n in self.nodes
        )

    def submit_task(self, name: str, payload: dict, priority: int = 0) -> DistributedTask:
        task = DistributedTask(name=name, payload=payload, priority=priority)
        node_id = self.scheduler.schedule(task, self.nodes)
        if node_id:
            self.executor.submit(self._execute_task, task)
            task.result = {
                "node_id": node_id,
                "execution_time_ms": random.uniform(10, 500),
                "output": f"Processed '{name}' on {node_id}",
            }
            task.status = TaskStatus.COMPLETED
        self.tasks.append(task)
        return task

    def _execute_task(self, task: DistributedTask):
        time.sleep(random.uniform(0.01, 0.1))
        task.completed_at = time.time()

    def distribute_across_cluster(self, data: list, workload: str = "translate") -> list[DistributedTask]:
        chunk_size = max(1, len(data) // len(self.nodes))
        tasks = []
        for i in range(0, len(data), chunk_size):
            chunk = data[i:i + chunk_size]
            task = self.submit_task(
                name=f"{workload}-chunk-{i // chunk_size}",
                payload={"data": chunk, "workload": workload, "offset": i},
            )
            tasks.append(task)
        return tasks

    def get_cluster_status(self) -> dict:
        healthy = sum(1 for n in self.nodes if n.is_healthy)
        return {
            "cluster": self.cluster_name,
            "topology": self.topology.value,
            "total_nodes": len(self.nodes),
            "healthy_nodes": healthy,
            "gpu_count": sum(n.gpu_count for n in self.nodes),
            "total_flops": self.total_flops,
            "tasks_submitted": len(self.tasks),
            "tasks_completed": sum(1 for t in self.tasks if t.status == TaskStatus.COMPLETED),
            "tasks_failed": sum(1 for t in self.tasks if t.status == TaskStatus.FAILED),
        }
