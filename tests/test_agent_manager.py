"""Tests for attack_sim.server.agent_manager."""

from datetime import datetime, timedelta, timezone

import pytest

from attack_sim.common.models import AgentInfo, AgentStatus
from attack_sim.server.agent_manager import AgentManager


@pytest.fixture()
def manager(tmp_path):
    return AgentManager(db_path=str(tmp_path / "test.db"))


class TestAgentManager:
    def test_register_returns_id(self, manager):
        info = AgentInfo(
            hostname="YOURHOST-WS01",
            ip_address="198.51.100.10",
            os_type="windows",
        )
        agent_id = manager.register(info)
        assert isinstance(agent_id, str)
        assert len(agent_id) > 0

    def test_get_agent(self, manager):
        info = AgentInfo(
            hostname="YOURHOST-DC01",
            ip_address="198.51.100.20",
            os_type="windows",
        )
        agent_id = manager.register(info)
        agent = manager.get_agent(agent_id)
        assert agent is not None
        assert agent.hostname == "YOURHOST-DC01"

    def test_get_agent_missing(self, manager):
        result = manager.get_agent("nonexistent-id")
        assert result is None

    def test_heartbeat_updates_timestamp(self, manager):
        info = AgentInfo(hostname="YOURHOST-WS02", ip_address="198.51.100.30")
        agent_id = manager.register(info)
        old_agent = manager.get_agent(agent_id)
        old_hb = old_agent.last_heartbeat

        manager.heartbeat(agent_id)
        updated = manager.get_agent(agent_id)
        assert updated.last_heartbeat >= old_hb

    def test_list_active_filters_dead(self, manager):
        alive_info = AgentInfo(
            hostname="YOURHOST-WS03",
            ip_address="198.51.100.40",
            last_heartbeat=datetime.now(timezone.utc),
        )
        dead_info = AgentInfo(
            hostname="YOURHOST-WS04",
            ip_address="198.51.100.50",
            last_heartbeat=datetime.now(timezone.utc) - timedelta(seconds=600),
        )
        alive_id = manager.register(alive_info)
        manager.register(dead_info)
        active = manager.list_active(timeout_seconds=120)
        active_ids = [a.agent_id for a in active]
        assert alive_id in active_ids

    def test_mark_dead(self, manager):
        info = AgentInfo(hostname="YOURHOST-WS05", ip_address="198.51.100.60")
        agent_id = manager.register(info)
        manager.mark_dead(agent_id)
        agent = manager.get_agent(agent_id)
        assert agent.status == AgentStatus.DEAD

    def test_assign_technique(self, manager):
        info = AgentInfo(hostname="YOURHOST-WS06", ip_address="198.51.100.70")
        agent_id = manager.register(info)
        manager.assign_technique(agent_id, "T1087.001")
        agent = manager.get_agent(agent_id)
        assert agent.status == AgentStatus.ACTIVE

    def test_register_multiple(self, manager):
        ids = []
        for i in range(3):
            info = AgentInfo(
                hostname=f"YOURHOST-WS{i:02d}",
                ip_address=f"198.51.100.{10 + i}",
            )
            ids.append(manager.register(info))
        assert len(set(ids)) == 3
