"""Agent group targeting -- organize agents by tags and assign technique subsets."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from attack_sim.common.models import AgentInfo


@dataclass
class AgentGroup:
    name: str
    tags: list[str] = field(default_factory=list)
    technique_filter: list[str] = field(default_factory=list)
    description: str = ""

    def matches(self, agent: AgentInfo) -> bool:
        if not self.tags:
            return True
        agent_tags = set(getattr(agent, "tags", []) or [])
        return bool(agent_tags & set(self.tags))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "tags": self.tags,
            "technique_filter": self.technique_filter,
            "description": self.description,
        }


class GroupManager:
    def __init__(self) -> None:
        self._groups: dict[str, AgentGroup] = {}
        self._presets()

    def _presets(self) -> None:
        self._groups["workstations"] = AgentGroup(
            name="workstations",
            tags=["workstation", "desktop", "laptop"],
            technique_filter=["T1059", "T1547", "T1053", "T1082", "T1087"],
            description="Endpoint-focused techniques for user workstations",
        )
        self._groups["servers"] = AgentGroup(
            name="servers",
            tags=["server", "dc", "web", "db"],
            technique_filter=["T1021", "T1003", "T1070", "T1562"],
            description="Lateral movement and credential access on servers",
        )
        self._groups["dmz"] = AgentGroup(
            name="dmz",
            tags=["dmz", "external", "web"],
            technique_filter=["T1018", "T1082", "T1059"],
            description="Discovery and execution in DMZ segment",
        )

    def create_group(
        self,
        name: str,
        tags: list[str],
        technique_filter: list[str] | None = None,
        description: str = "",
    ) -> AgentGroup:
        group = AgentGroup(
            name=name,
            tags=tags,
            technique_filter=technique_filter or [],
            description=description,
        )
        self._groups[name] = group
        return group

    def get_group(self, name: str) -> AgentGroup | None:
        return self._groups.get(name)

    def list_groups(self) -> list[AgentGroup]:
        return list(self._groups.values())

    def delete_group(self, name: str) -> bool:
        return self._groups.pop(name, None) is not None

    def resolve_agents(
        self, group_name: str, all_agents: list[AgentInfo]
    ) -> list[AgentInfo]:
        group = self._groups.get(group_name)
        if group is None:
            return []
        return [a for a in all_agents if group.matches(a)]

    def resolve_techniques(
        self, group_name: str, available_techniques: list[str]
    ) -> list[str]:
        group = self._groups.get(group_name)
        if group is None or not group.technique_filter:
            return available_techniques
        return [
            t for t in available_techniques
            if any(t.startswith(prefix) for prefix in group.technique_filter)
        ]

    def build_targeting_plan(
        self,
        groups: list[str],
        all_agents: list[AgentInfo],
        all_techniques: list[str],
    ) -> list[dict[str, Any]]:
        plan = []
        for group_name in groups:
            agents = self.resolve_agents(group_name, all_agents)
            techniques = self.resolve_techniques(group_name, all_techniques)
            plan.append({
                "group": group_name,
                "agents": [a.agent_id for a in agents],
                "agent_count": len(agents),
                "techniques": techniques,
                "technique_count": len(techniques),
            })
        return plan
