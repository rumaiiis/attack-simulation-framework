"""Manages agent lifecycle, heartbeats, and task assignment."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from attack_sim.common.models import AgentInfo, AgentStatus
from attack_sim.server.models import ServerDB

logger = logging.getLogger(__name__)


class AgentManager:
    def __init__(self, db: ServerDB) -> None:
        self._db = db
        self._agents: dict[str, AgentInfo] = {}
        self._assignments: dict[str, list[str]] = {}
        self._load_from_db()

    def _load_from_db(self) -> None:
        for agent in self._db.list_agents():
            self._agents[agent.agent_id] = agent

    def register_agent(self, info: AgentInfo) -> str:
        info.status = AgentStatus.REGISTERED
        info.registered_at = datetime.now(timezone.utc)
        info.last_heartbeat = datetime.now(timezone.utc)
        self._agents[info.agent_id] = info
        self._db.save_agent(info)
        logger.info("Agent registered: %s (%s)", info.agent_id, info.hostname)
        return info.agent_id

    def heartbeat(self, agent_id: str) -> bool:
        agent = self._agents.get(agent_id)
        if agent is None:
            return False
        agent.last_heartbeat = datetime.now(timezone.utc)
        if agent.status == AgentStatus.REGISTERED or agent.status == AgentStatus.DEAD:
            agent.status = AgentStatus.ACTIVE
        self._db.save_agent(agent)
        return True

    def get_agent(self, agent_id: str) -> AgentInfo | None:
        return self._agents.get(agent_id)

    def list_active_agents(self) -> list[AgentInfo]:
        return [
            a for a in self._agents.values()
            if a.status in (AgentStatus.ACTIVE, AgentStatus.IDLE) and a.is_alive()
        ]

    def mark_dead(self, agent_id: str) -> bool:
        agent = self._agents.get(agent_id)
        if agent is None:
            return False
        agent.status = AgentStatus.DEAD
        self._db.save_agent(agent)
        logger.info("Agent marked dead: %s", agent_id)
        return True

    def assign_technique(self, agent_id: str, technique_id: str) -> bool:
        agent = self._agents.get(agent_id)
        if agent is None:
            return False
        if agent.status == AgentStatus.DEAD:
            return False
        if agent_id not in self._assignments:
            self._assignments[agent_id] = []
        self._assignments[agent_id].append(technique_id)
        agent.status = AgentStatus.ACTIVE
        self._db.save_agent(agent)
        logger.info("Assigned %s to agent %s", technique_id, agent_id)
        return True

    def get_assignments(self, agent_id: str) -> list[str]:
        return list(self._assignments.get(agent_id, []))

    def clear_assignments(self, agent_id: str) -> None:
        self._assignments.pop(agent_id, None)
