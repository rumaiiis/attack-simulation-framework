"""Tests for attack_sim.agent.collector."""

import pytest

from attack_sim.agent.collector import Collector


@pytest.fixture()
def collector():
    return Collector(demo_mode=True)


class TestCollector:
    def test_demo_mode_returns_hostname(self, collector):
        info = collector.gather()
        assert info.hostname != ""

    def test_demo_mode_returns_ip(self, collector):
        info = collector.gather()
        assert info.ip_address != ""

    def test_fields_populated(self, collector):
        info = collector.gather()
        assert info.os_type != ""
        assert info.username != ""

    def test_gather_returns_agent_info(self, collector):
        from attack_sim.common.models import AgentInfo
        info = collector.gather()
        assert isinstance(info, AgentInfo)
