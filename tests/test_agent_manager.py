"""Tests for attack_sim.server.agent_manager."""

from datetime import datetime, timedelta, timezone

import pytest

from attack_sim.common.models import AgentInfo, AgentStatus
from attack_sim.server.agent_manager import AgentManager
from attack_sim.server.models import ServerDB


@pytest.fixture()
def manager(tmp_path):
    db = ServerDB(str(tmp_path / "test.db"))
    return AgentManager(db)


class TestAgentManager:
    def test_register_returns_id(self, manager):
        info = AgentInfo(
            hostname="YOURHOST-WS01",
            ip_address="198.51.100.10",
            os_type="windows",
        )
        agent_id = manager.register_agent(info)
        assert isinstance(agent_id, str)
        assert len(agent_id) > 0

    def test_get_agent(self, manager):
        info = AgentInfo(
            hostname="YOURHOST-DC01",
            ip_address="198.51.100.20",
            os_type="windows",
        )
        agent_id = manager.register_agent(info)
        agent = manager.get_agent(agent_id)
        assert agent is not None
        assert agent.hostname == "YOURHOST-DC01"

    def test_get_agent_missing(self, manager):
        result = manager.get_agent("nonexistent-id")
        assert result is None

    def test_heartbeat_updates_timestamp(self, manager):
        info = AgentInfo(hostname="YOURHOST-WS02", ip_address="198.51.100.30")
        agent_id = manager.register_agent(info)
        old_agent = manager.get_agent(agent_id)
        old_hb = old_agent.last_heartbeat

        manager.heartbeat(agent_id)
        updated = manager.get_agent(agent_id)
        assert updated.last_heartbeat >= old_hb

    def test_list_active_filters_dead(self, manager):
        alive_info = AgentInfo(
            hostname="YOURHOST-WS03",
            ip_address="198.51.100.40",
        )
        dead_info = AgentInfo(
            hostname="YOURHOST-WS04",
            ip_address="198.51.100.50",
        )
        alive_id = manager.register_agent(alive_info)
        dead_id = manager.register_agent(dead_info)
        manager.heartbeat(alive_id)
        manager.heartbeat(dead_id)
        manager.mark_dead(dead_id)
        active = manager.list_active_agents()
        active_ids = [a.agent_id for a in active]
        assert alive_id in active_ids
        assert dead_id not in active_ids

    def test_mark_dead(self, manager):
        info = AgentInfo(hostname="YOURHOST-WS05", ip_address="198.51.100.60")
        agent_id = manager.register_agent(info)
        manager.mark_dead(agent_id)
        agent = manager.get_agent(agent_id)
        assert agent.status == AgentStatus.DEAD

    def test_assign_technique(self, manager):
        info = AgentInfo(hostname="YOURHOST-WS06", ip_address="198.51.100.70")
        agent_id = manager.register_agent(info)
        result = manager.assign_technique(agent_id, "T1087.001")
        assert result is True

    def test_register_multiple(self, manager):
        ids = []
        for i in range(3):
            info = AgentInfo(
                hostname=f"YOURHOST-WS{i:02d}",
                ip_address=f"198.51.100.{10 + i}",
            )
            ids.append(manager.register_agent(info))
        assert len(set(ids)) == 3
