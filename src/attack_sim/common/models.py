"""Shared data models for server and agent communication."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class AgentStatus(str, Enum):
    REGISTERED = "registered"
    ACTIVE = "active"
    IDLE = "idle"
    DEAD = "dead"


class TechniqueResult(str, Enum):
    SUCCESS = "success"
    BLOCKED = "blocked"
    ERROR = "error"
    SKIPPED = "skipped"
    PENDING = "pending"


class CampaignStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    ABORTED = "aborted"


@dataclass
class AgentInfo:
    agent_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    hostname: str = ""
    ip_address: str = ""
    os_type: str = ""
    os_version: str = ""
    username: str = ""
    status: AgentStatus = AgentStatus.REGISTERED
    last_heartbeat: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    registered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    tags: list[str] = field(default_factory=list)

    def is_alive(self, timeout_seconds: int = 120) -> bool:
        delta = (datetime.now(timezone.utc) - self.last_heartbeat).total_seconds()
        return delta < timeout_seconds

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "hostname": self.hostname,
            "ip_address": self.ip_address,
            "os_type": self.os_type,
            "os_version": self.os_version,
            "username": self.username,
            "status": self.status.value,
            "last_heartbeat": self.last_heartbeat.isoformat(),
            "registered_at": self.registered_at.isoformat(),
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AgentInfo:
        info = cls(
            agent_id=data.get("agent_id", str(uuid.uuid4())[:8]),
            hostname=data.get("hostname", ""),
            ip_address=data.get("ip_address", ""),
            os_type=data.get("os_type", ""),
            os_version=data.get("os_version", ""),
            username=data.get("username", ""),
            tags=data.get("tags", []),
        )
        if "status" in data:
            info.status = AgentStatus(data["status"])
        return info


@dataclass
class AtomicTest:
    name: str
    command: str
    cleanup: str | None = None
    elevation_required: bool = False
    supported_platforms: list[str] = field(default_factory=lambda: ["windows"])


@dataclass
class Detection:
    sigma_rule: str = ""
    expected_logs: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class MitreMapping:
    tactic: str = ""
    tactic_id: str = ""
    technique: str = ""
    subtechnique: str = ""


@dataclass
class Technique:
    id: str = ""
    name: str = ""
    tactic: str = ""
    platform: str = "windows"
    description: str = ""
    risk_level: str = ""
    demo_output: str = ""
    atomic_tests: list[AtomicTest] = field(default_factory=list)
    detection: Detection = field(default_factory=Detection)
    mitre_attack: MitreMapping = field(default_factory=MitreMapping)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "tactic": self.tactic,
            "platform": self.platform,
            "description": self.description,
            "mitre_attack": {
                "tactic": self.mitre_attack.tactic,
                "tactic_id": self.mitre_attack.tactic_id,
                "technique": self.mitre_attack.technique,
                "subtechnique": self.mitre_attack.subtechnique,
            },
        }


@dataclass
class ExecutionResult:
    technique_id: str = ""
    technique_name: str = ""
    test_name: str = ""
    agent_id: str = ""
    result: TechniqueResult = TechniqueResult.PENDING
    output: str = ""
    error: str = ""
    duration_ms: int = 0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    detected: bool = False
    detection_source: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "technique_id": self.technique_id,
            "technique_name": self.technique_name,
            "test_name": self.test_name,
            "agent_id": self.agent_id,
            "result": self.result.value,
            "output": self.output,
            "error": self.error,
            "duration_ms": self.duration_ms,
            "timestamp": self.timestamp.isoformat(),
            "detected": self.detected,
            "detection_source": self.detection_source,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExecutionResult:
        r = cls(
            technique_id=data.get("technique_id", ""),
            technique_name=data.get("technique_name", ""),
            test_name=data.get("test_name", ""),
            agent_id=data.get("agent_id", ""),
            output=data.get("output", ""),
            error=data.get("error", ""),
            duration_ms=data.get("duration_ms", 0),
            detected=data.get("detected", False),
            detection_source=data.get("detection_source", ""),
        )
        if "result" in data:
            r.result = TechniqueResult(data["result"])
        if "timestamp" in data:
            r.timestamp = datetime.fromisoformat(data["timestamp"])
        return r


@dataclass
class PlaybookPhase:
    name: str = ""
    techniques: list[str] = field(default_factory=list)
    delay_seconds: int = 5


@dataclass
class Playbook:
    name: str = ""
    description: str = ""
    author: str = ""
    version: str = "1.0"
    phases: list[PlaybookPhase] = field(default_factory=list)

    def technique_ids(self) -> list[str]:
        ids: list[str] = []
        for phase in self.phases:
            ids.extend(phase.techniques)
        return ids


@dataclass
class Campaign:
    campaign_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    playbook_name: str = ""
    status: CampaignStatus = CampaignStatus.PENDING
    target_agents: list[str] = field(default_factory=list)
    results: list[ExecutionResult] = field(default_factory=list)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    current_phase: str = ""

    def duration_seconds(self) -> float:
        if not self.started_at:
            return 0.0
        end = self.completed_at or datetime.now(timezone.utc)
        return (end - self.started_at).total_seconds()

    def success_rate(self) -> float:
        if not self.results:
            return 0.0
        ok = sum(1 for r in self.results if r.result == TechniqueResult.SUCCESS)
        return (ok / len(self.results)) * 100

    def detection_rate(self) -> float:
        completed = [r for r in self.results if r.result != TechniqueResult.PENDING]
        if not completed:
            return 0.0
        detected = sum(1 for r in completed if r.detected)
        return (detected / len(completed)) * 100

    def to_dict(self) -> dict[str, Any]:
        return {
            "campaign_id": self.campaign_id,
            "playbook_name": self.playbook_name,
            "status": self.status.value,
            "target_agents": self.target_agents,
            "current_phase": self.current_phase,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "results_count": len(self.results),
            "success_rate": round(self.success_rate(), 1),
            "detection_rate": round(self.detection_rate(), 1),
        }
