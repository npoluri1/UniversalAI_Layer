import time
import uuid
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class SLAStatus(Enum):
    ACTIVE = "active"
    WARNING = "warning"
    BREACHED = "breached"
    EXPIRED = "expired"


@dataclass
class SLAContract:
    sla_id: str = field(default_factory=lambda: f"SLA-{uuid.uuid4().hex[:6].upper()}")
    uptime_guarantee_pct: float = 99.9
    max_latency_ms: int = 500
    max_latency_p99_ms: int = 2000
    support_response_time_min: int = 60
    max_concurrent_users: int = 100
    data_retention_days: int = 90
    penalty_per_violation_usd: float = 100.0
    status: SLAStatus = SLAStatus.ACTIVE


@dataclass
class Workspace:
    workspace_id: str = field(default_factory=lambda: f"ws-{uuid.uuid4().hex[:8]}")
    name: str = ""
    owner_id: str = ""
    members: list = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    settings: dict = field(default_factory=lambda: {"default_language": "en", "max_members": 25})
    custom_domain: str = ""
    white_label_enabled: bool = False


@dataclass
class Team:
    team_id: str = field(default_factory=lambda: f"team-{uuid.uuid4().hex[:6]}")
    name: str = ""
    workspace_id: str = ""
    members: list = field(default_factory=list)
    roles: dict = field(default_factory=dict)

    def add_member(self, user_id: str, role: str = "member"):
        if user_id not in self.members:
            self.members.append(user_id)
            self.roles[user_id] = role

    def remove_member(self, user_id: str):
        if user_id in self.members:
            self.members.remove(user_id)
            self.roles.pop(user_id, None)


class SLAManager:
    def __init__(self):
        self.contracts: dict[str, SLAContract] = {}
        self.violations: list = []

    def create_contract(self, user_id: str, uptime: float = 99.9, latency_ms: int = 500) -> SLAContract:
        contract = SLAContract(uptime_guarantee_pct=uptime, max_latency_ms=latency_ms)
        self.contracts[user_id] = contract
        return contract

    def record_latency(self, user_id: str, latency_ms: float):
        contract = self.contracts.get(user_id)
        if not contract:
            return
        if latency_ms > contract.max_latency_ms:
            contract.status = SLAStatus.WARNING
        if latency_ms > contract.max_latency_p99_ms:
            contract.status = SLAStatus.BREACHED
            self.violations.append({
                "user_id": user_id, "type": "latency", "value": latency_ms, "threshold": contract.max_latency_p99_ms, "time": time.time()})

    def get_status(self, user_id: str) -> dict:
        contract = self.contracts.get(user_id)
        if not contract:
            return {"status": "no_contract"}
        violations_count = sum(1 for v in self.violations if v["user_id"] == user_id)
        return {
            "sla_id": contract.sla_id,
            "uptime_guarantee": f"{contract.uptime_guarantee_pct}%",
            "max_latency_ms": contract.max_latency_ms,
            "status": contract.status.value,
            "violations": violations_count,
            "total_penalties": violations_count * contract.penalty_per_violation_usd,
        }


class EnterpriseManager:
    def __init__(self):
        self.workspaces: dict[str, Workspace] = {}
        self.teams: dict[str, Team] = {}
        self.sla = SLAManager()

    def create_workspace(self, name: str, owner_id: str, settings: dict = None) -> Workspace:
        ws = Workspace(name=name, owner_id=owner_id, settings=settings or {})
        ws.members.append(owner_id)
        self.workspaces[ws.workspace_id] = ws
        logger.info(f"Workspace '{name}' created by {owner_id}")
        return ws

    def add_member(self, workspace_id: str, user_id: str, role: str = "member") -> bool:
        ws = self.workspaces.get(workspace_id)
        if ws and len(ws.members) < ws.settings.get("max_members", 25) and user_id not in ws.members:
            ws.members.append(user_id)
            return True
        return False

    def create_team(self, name: str, workspace_id: str) -> Team:
        team = Team(name=name, workspace_id=workspace_id)
        self.teams[team.team_id] = team
        return team

    def get_workspace(self, workspace_id: str) -> Optional[Workspace]:
        return self.workspaces.get(workspace_id)

    def get_status(self) -> dict:
        return {
            "workspaces": len(self.workspaces),
            "teams": len(self.teams),
            "total_members": sum(len(ws.members) for ws in self.workspaces.values()),
            "sla_contracts": len(self.sla.contracts),
        }
