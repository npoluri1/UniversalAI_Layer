"""
LangGraph Core — Graph-based agent orchestration, state management,
conditional routing, and parallel execution for multi-agent workflows.
"""

import time
import uuid
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)


class NodeType(Enum):
    AGENT = "agent"
    TOOL = "tool"
    CONDITION = "condition"
    INPUT = "input"
    OUTPUT = "output"
    PARALLEL = "parallel"
    SUBGRAPH = "subgraph"


@dataclass
class GraphState:
    """State passed through the graph execution."""
    messages: list = field(default_factory=list)
    data: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    error: Optional[str] = None
    is_complete: bool = False

    def update(self, key: str, value: Any):
        self.data[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def add_message(self, role: str, content: str):
        self.messages.append({"role": role, "content": content, "timestamp": time.time()})


@dataclass
class AgentNode:
    """A node in the agent graph representing an agent or action."""
    node_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    node_type: NodeType = NodeType.AGENT
    handler: Optional[Callable] = None
    config: dict = field(default_factory=dict)
    description: str = ""


@dataclass
class AgentEdge:
    """An edge connecting two nodes in the agent graph."""
    source: str = ""
    target: str = ""
    condition: Optional[Callable] = None
    label: str = "default"


class AgentGraph:
    """A directed graph of agent nodes for workflow orchestration."""

    def __init__(self, name: str = "agent-graph"):
        self.name = name
        self.nodes: dict[str, AgentNode] = {}
        self.edges: list[AgentEdge] = []
        self.entry_point: Optional[str] = None

    def add_node(self, name: str, handler: Callable = None,
                 node_type: NodeType = NodeType.AGENT, config: dict = None,
                 description: str = "") -> AgentNode:
        """Add a node to the graph."""
        node = AgentNode(
            name=name,
            node_type=node_type,
            handler=handler,
            config=config or {},
            description=description,
        )
        self.nodes[name] = node
        return node

    def add_edge(self, source: str, target: str, condition: Callable = None, label: str = "default"):
        """Add an edge between two nodes."""
        self.edges.append(AgentEdge(source=source, target=target, condition=condition, label=label))

    def set_entry_point(self, node_name: str):
        """Set the entry point of the graph."""
        self.entry_point = node_name

    def get_next_nodes(self, current: str, state: GraphState = None) -> list[str]:
        """Get the next nodes to execute based on current node and state."""
        next_nodes = []
        for edge in self.edges:
            if edge.source == current:
                if edge.condition and state:
                    if not edge.condition(state):
                        continue
                next_nodes.append(edge.target)
        return next_nodes

    def visualize(self) -> str:
        """Generate a text-based visualization of the graph."""
        lines = [f"Graph: {self.name}", "=" * 40]
        for name, node in self.nodes.items():
            lines.append(f"  [{node.node_type.value}] {name}")
        lines.append("")
        lines.append("Edges:")
        for edge in self.edges:
            cond = f" [{edge.label}]" if edge.label != "default" else ""
            lines.append(f"  {edge.source} -> {edge.target}{cond}")
        return "\n".join(lines)

    def get_status(self) -> dict:
        return {
            "name": self.name,
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "entry_point": self.entry_point,
            "node_types": {t.value: sum(1 for n in self.nodes.values() if n.node_type == t) for t in NodeType},
        }


class GraphExecutor:
    """Executes agent graphs with parallel and conditional routing support."""

    def __init__(self, graph: AgentGraph, max_workers: int = 4):
        self.graph = graph
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.execution_history: list = []

    def execute(self, initial_state: GraphState = None) -> GraphState:
        """Execute the graph from entry point to completion."""
        state = initial_state or GraphState()
        if not self.graph.entry_point:
            state.error = "No entry point set"
            return state

        start_time = time.time()
        current = self.graph.entry_point
        visited = set()
        max_steps = 100
        steps = 0

        while current and steps < max_steps:
            steps += 1
            visited.add(current)
            node = self.graph.nodes.get(current)
            if not node:
                state.error = f"Node '{current}' not found"
                break

            step_start = time.time()
            try:
                if node.handler:
                    result = node.handler(state)
                    if isinstance(result, dict):
                        state.data.update(result)
                else:
                    state.add_message("system", f"Executed node: {current}")

                self.execution_history.append({
                    "node": current,
                    "type": node.node_type.value,
                    "duration_ms": (time.time() - step_start) * 1000,
                })
            except Exception as e:
                state.error = f"Node '{current}' failed: {e}"
                logger.error(f"Graph execution failed at node '{current}': {e}")
                break

            next_nodes = self.graph.get_next_nodes(current, state)
            if not next_nodes:
                break
            elif len(next_nodes) == 1:
                current = next_nodes[0]
            else:
                futures = {}
                for nn in next_nodes:
                    future = self.executor.submit(self._execute_node, nn, state)
                    futures[future] = nn

                for future in as_completed(futures):
                    nn = futures[future]
                    try:
                        result = future.result()
                        if isinstance(result, dict):
                            state.data.update(result)
                    except Exception as e:
                        logger.error(f"Parallel node '{nn}' failed: {e}")

                # After parallel nodes, find common next targets to continue
                all_targets = set()
                for nn in next_nodes:
                    targets = self.graph.get_next_nodes(nn, state)
                    all_targets.update(targets)
                if len(all_targets) == 1:
                    current = list(all_targets)[0]
                elif len(all_targets) > 1:
                    current = list(all_targets)[0]
                else:
                    break

        state.metadata["execution_time_ms"] = (time.time() - start_time) * 1000
        state.metadata["nodes_visited"] = len(visited)
        state.metadata["steps"] = steps
        state.is_complete = True
        return state

    def _execute_node(self, node_name: str, state: GraphState) -> dict:
        node = self.graph.nodes.get(node_name)
        if node and node.handler:
            return node.handler(state)
        return {}

    def get_execution_report(self) -> dict:
        return {
            "graph": self.graph.name,
            "total_nodes_executed": len(self.execution_history),
            "nodes": self.execution_history,
            "total_time_ms": sum(e["duration_ms"] for e in self.execution_history),
        }
