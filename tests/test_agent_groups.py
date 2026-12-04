"""Tests for agent group targeting."""

from attack_sim.common.models import AgentInfo
from attack_sim.server.agent_groups import AgentGroup, GroupManager


def _make_agent(agent_id="agent-01", tags=None):
    return AgentInfo(
        agent_id=agent_id,
        hostname=f"{agent_id}.lab.test",
        tags=tags or [],
    )


def test_agent_group_matches_with_tag():
    group = AgentGroup(name="web", tags=["web", "dmz"])
    agent = _make_agent(tags=["web", "frontend"])
    assert group.matches(agent)


def test_agent_group_no_match():
    group = AgentGroup(name="web", tags=["web"])
    agent = _make_agent(tags=["db", "internal"])
    assert not group.matches(agent)


def test_agent_group_empty_tags_matches_all():
    group = AgentGroup(name="all", tags=[])
    agent = _make_agent(tags=["anything"])
    assert group.matches(agent)


def test_agent_group_to_dict():
    group = AgentGroup(name="test", tags=["a", "b"], description="Test group")
    d = group.to_dict()
    assert d["name"] == "test"
    assert d["tags"] == ["a", "b"]


def test_group_manager_presets():
    gm = GroupManager()
    groups = gm.list_groups()
    names = [g.name for g in groups]
    assert "workstations" in names
    assert "servers" in names
    assert "dmz" in names


def test_group_manager_create():
    gm = GroupManager()
    group = gm.create_group("custom", tags=["custom-tag"], description="Custom group")
    assert group.name == "custom"
    assert gm.get_group("custom") is not None


def test_group_manager_delete():
    gm = GroupManager()
    gm.create_group("temp", tags=["x"])
    assert gm.delete_group("temp")
    assert gm.get_group("temp") is None


def test_group_manager_delete_nonexistent():
    gm = GroupManager()
    assert not gm.delete_group("does-not-exist")


def test_resolve_agents():
    gm = GroupManager()
    agents = [
        _make_agent("ws-01", tags=["workstation"]),
        _make_agent("srv-01", tags=["server", "dc"]),
        _make_agent("dmz-01", tags=["dmz", "web"]),
    ]
    ws = gm.resolve_agents("workstations", agents)
    assert len(ws) == 1
    assert ws[0].agent_id == "ws-01"


def test_resolve_agents_nonexistent_group():
    gm = GroupManager()
    result = gm.resolve_agents("nope", [_make_agent()])
    assert result == []


def test_resolve_techniques():
    gm = GroupManager()
    all_tech = ["T1059.001", "T1059.003", "T1021.002", "T1003.001", "T1547.001"]
    ws_tech = gm.resolve_techniques("workstations", all_tech)
    assert "T1059.001" in ws_tech
    assert "T1059.003" in ws_tech
    assert "T1547.001" in ws_tech
    assert "T1021.002" not in ws_tech


def test_resolve_techniques_nonexistent_group():
    gm = GroupManager()
    all_tech = ["T1059.001"]
    result = gm.resolve_techniques("nope", all_tech)
    assert result == all_tech


def test_build_targeting_plan():
    gm = GroupManager()
    agents = [
        _make_agent("ws-01", tags=["workstation"]),
        _make_agent("srv-01", tags=["server"]),
    ]
    all_tech = ["T1059.001", "T1021.002", "T1003.001", "T1082"]
    plan = gm.build_targeting_plan(["workstations", "servers"], agents, all_tech)
    assert len(plan) == 2
    assert plan[0]["group"] == "workstations"
    assert plan[0]["agent_count"] == 1
    assert plan[1]["group"] == "servers"


def test_build_targeting_plan_empty_groups():
    gm = GroupManager()
    plan = gm.build_targeting_plan([], [], [])
    assert plan == []
