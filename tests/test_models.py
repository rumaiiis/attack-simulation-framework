"""Tests for attack_sim.common.models."""

from datetime import datetime, timedelta, timezone

import pytest

from attack_sim.common.models import (
    AgentInfo,
    AgentStatus,
    Campaign,
    CampaignStatus,
    ExecutionResult,
    Playbook,
    PlaybookPhase,
    Technique,
    TechniqueResult,
)


class TestAgentStatus:
    def test_enum_values(self):
        assert AgentStatus.REGISTERED.value == "registered"
        assert AgentStatus.ACTIVE.value == "active"
        assert AgentStatus.IDLE.value == "idle"
        assert AgentStatus.DEAD.value == "dead"


class TestTechniqueResult:
    def test_enum_values(self):
        assert TechniqueResult.SUCCESS.value == "success"
        assert TechniqueResult.BLOCKED.value == "blocked"
        assert TechniqueResult.ERROR.value == "error"
        assert TechniqueResult.SKIPPED.value == "skipped"
        assert TechniqueResult.PENDING.value == "pending"


class TestCampaignStatus:
    def test_enum_values(self):
        assert CampaignStatus.PENDING.value == "pending"
        assert CampaignStatus.RUNNING.value == "running"
        assert CampaignStatus.COMPLETED.value == "completed"
        assert CampaignStatus.ABORTED.value == "aborted"


class TestAgentInfo:
    def test_to_dict_from_dict_roundtrip(self):
        agent = AgentInfo(
            agent_id="agt-0001",
            hostname="YOURHOST-WS01",
            ip_address="198.51.100.10",
            os_type="windows",
            os_version="10.0.19045",
            username="testuser",
            status=AgentStatus.ACTIVE,
            tags=["workstation", "demo"],
        )
        d = agent.to_dict()
        restored = AgentInfo.from_dict(d)
        assert restored.agent_id == agent.agent_id
        assert restored.hostname == agent.hostname
        assert restored.ip_address == agent.ip_address
        assert restored.os_type == agent.os_type
        assert restored.username == agent.username
        assert restored.status == AgentStatus.ACTIVE
        assert restored.tags == ["workstation", "demo"]

    def test_from_dict_defaults(self):
        agent = AgentInfo.from_dict({})
        assert agent.hostname == ""
        assert agent.ip_address == ""
        assert agent.os_type == ""
        assert agent.tags == []

    def test_is_alive_within_timeout(self):
        agent = AgentInfo(last_heartbeat=datetime.now(timezone.utc))
        assert agent.is_alive(timeout_seconds=120) is True

    def test_is_alive_expired(self):
        old = datetime.now(timezone.utc) - timedelta(seconds=300)
        agent = AgentInfo(last_heartbeat=old)
        assert agent.is_alive(timeout_seconds=120) is False

    def test_is_alive_custom_timeout(self):
        recent = datetime.now(timezone.utc) - timedelta(seconds=5)
        agent = AgentInfo(last_heartbeat=recent)
        assert agent.is_alive(timeout_seconds=10) is True
        assert agent.is_alive(timeout_seconds=3) is False

    def test_to_dict_has_all_keys(self):
        agent = AgentInfo(agent_id="abc123")
        d = agent.to_dict()
        expected_keys = {
            "agent_id", "hostname", "ip_address", "os_type", "os_version",
            "username", "status", "last_heartbeat", "registered_at", "tags",
        }
        assert set(d.keys()) == expected_keys


class TestExecutionResult:
    def test_to_dict_serialization(self):
        r = ExecutionResult(
            technique_id="T1087.001",
            technique_name="Account Discovery: Local",
            test_name="net_user_enum",
            agent_id="agt-0001",
            result=TechniqueResult.SUCCESS,
            output="Administrator\nGuest",
            duration_ms=142,
            detected=True,
            detection_source="Sigma: win_net_user",
        )
        d = r.to_dict()
        assert d["technique_id"] == "T1087.001"
        assert d["result"] == "success"
        assert d["detected"] is True
        assert d["duration_ms"] == 142

    def test_from_dict_roundtrip(self):
        original = ExecutionResult(
            technique_id="T1082",
            technique_name="System Information Discovery",
            result=TechniqueResult.BLOCKED,
            detected=False,
        )
        d = original.to_dict()
        restored = ExecutionResult.from_dict(d)
        assert restored.technique_id == "T1082"
        assert restored.result == TechniqueResult.BLOCKED
        assert restored.detected is False

    def test_from_dict_preserves_timestamp(self):
        ts = datetime(2024, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
        d = {"timestamp": ts.isoformat(), "result": "error"}
        r = ExecutionResult.from_dict(d)
        assert r.timestamp == ts
        assert r.result == TechniqueResult.ERROR


class TestCampaign:
    def _make_result(self, result: TechniqueResult, detected: bool = False) -> ExecutionResult:
        return ExecutionResult(result=result, detected=detected)

    def test_success_rate_no_results(self):
        c = Campaign()
        assert c.success_rate() == 0.0

    def test_success_rate_mixed(self):
        c = Campaign(results=[
            self._make_result(TechniqueResult.SUCCESS),
            self._make_result(TechniqueResult.SUCCESS),
            self._make_result(TechniqueResult.BLOCKED),
            self._make_result(TechniqueResult.ERROR),
        ])
        assert c.success_rate() == 50.0

    def test_detection_rate_excludes_pending(self):
        c = Campaign(results=[
            self._make_result(TechniqueResult.SUCCESS, detected=True),
            self._make_result(TechniqueResult.BLOCKED, detected=False),
            self._make_result(TechniqueResult.PENDING, detected=False),
        ])
        assert c.detection_rate() == 50.0

    def test_detection_rate_no_completed(self):
        c = Campaign(results=[
            self._make_result(TechniqueResult.PENDING),
        ])
        assert c.detection_rate() == 0.0

    def test_to_dict_structure(self):
        c = Campaign(
            campaign_id="camp-01",
            playbook_name="lateral_movement_playbook",
            status=CampaignStatus.RUNNING,
        )
        d = c.to_dict()
        assert d["campaign_id"] == "camp-01"
        assert d["status"] == "running"
        assert d["playbook_name"] == "lateral_movement_playbook"
        assert "success_rate" in d
        assert "detection_rate" in d

    def test_duration_seconds_not_started(self):
        c = Campaign()
        assert c.duration_seconds() == 0.0


class TestPlaybook:
    def test_technique_ids_across_phases(self):
        pb = Playbook(
            name="test_playbook",
            phases=[
                PlaybookPhase(name="recon", techniques=["T1087.001", "T1082"]),
                PlaybookPhase(name="cred", techniques=["T1003.001"]),
            ],
        )
        ids = pb.technique_ids()
        assert ids == ["T1087.001", "T1082", "T1003.001"]

    def test_technique_ids_empty(self):
        pb = Playbook()
        assert pb.technique_ids() == []


class TestTechnique:
    def test_to_dict(self):
        t = Technique(
            id="T1087.001",
            name="Account Discovery: Local",
            tactic="discovery",
            platform="windows",
        )
        d = t.to_dict()
        assert d["id"] == "T1087.001"
        assert d["tactic"] == "discovery"
        assert "mitre_attack" in d
