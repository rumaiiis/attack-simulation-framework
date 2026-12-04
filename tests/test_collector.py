"""Tests for attack_sim.agent.collector."""

from attack_sim.agent.collector import SystemCollector
from attack_sim.common.models import AgentInfo


class TestSystemCollector:
    def test_demo_hostname(self):
        c = SystemCollector(demo=True)
        info = c.collect()
        assert info.hostname != ""

    def test_demo_ip(self):
        c = SystemCollector(demo=True)
        info = c.collect()
        assert info.ip_address != ""

    def test_fields_populated(self):
        c = SystemCollector(demo=True)
        info = c.collect()
        assert info.os_type != ""
        assert info.username != ""

    def test_returns_agent_info(self):
        c = SystemCollector(demo=True)
        info = c.collect()
        assert isinstance(info, AgentInfo)
