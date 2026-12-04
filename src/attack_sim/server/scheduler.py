"""Campaign scheduling -- run campaigns on a cron-like schedule or at a specific time."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ScheduleFrequency(str, Enum):
    ONCE = "once"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class ScheduleStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    EXPIRED = "expired"


@dataclass
class ScheduledCampaign:
    schedule_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    playbook_name: str = ""
    target_agents: list[str] = field(default_factory=list)
    agent_tags: list[str] = field(default_factory=list)
    frequency: ScheduleFrequency = ScheduleFrequency.ONCE
    status: ScheduleStatus = ScheduleStatus.ACTIVE
    next_run: Optional[datetime] = None
    last_run: Optional[datetime] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    run_count: int = 0
    max_runs: Optional[int] = None
    description: str = ""

    def is_due(self, now: Optional[datetime] = None) -> bool:
        if self.status != ScheduleStatus.ACTIVE:
            return False
        if self.max_runs is not None and self.run_count >= self.max_runs:
            return False
        now = now or datetime.now(timezone.utc)
        return self.next_run is not None and now >= self.next_run

    def advance(self) -> None:
        self.last_run = datetime.now(timezone.utc)
        self.run_count += 1

        if self.max_runs is not None and self.run_count >= self.max_runs:
            self.status = ScheduleStatus.COMPLETED
            self.next_run = None
            return

        if self.frequency == ScheduleFrequency.ONCE:
            self.status = ScheduleStatus.COMPLETED
            self.next_run = None
        elif self.frequency == ScheduleFrequency.DAILY:
            self.next_run = self.last_run + timedelta(days=1)
        elif self.frequency == ScheduleFrequency.WEEKLY:
            self.next_run = self.last_run + timedelta(weeks=1)
        elif self.frequency == ScheduleFrequency.MONTHLY:
            self.next_run = self.last_run + timedelta(days=30)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schedule_id": self.schedule_id,
            "playbook_name": self.playbook_name,
            "target_agents": self.target_agents,
            "agent_tags": self.agent_tags,
            "frequency": self.frequency.value,
            "status": self.status.value,
            "next_run": self.next_run.isoformat() if self.next_run else None,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "created_at": self.created_at.isoformat(),
            "run_count": self.run_count,
            "max_runs": self.max_runs,
            "description": self.description,
        }


class CampaignScheduler:
    def __init__(self) -> None:
        self._schedules: dict[str, ScheduledCampaign] = {}

    def create_schedule(
        self,
        playbook_name: str,
        target_agents: list[str] | None = None,
        agent_tags: list[str] | None = None,
        frequency: ScheduleFrequency = ScheduleFrequency.ONCE,
        start_at: datetime | None = None,
        max_runs: int | None = None,
        description: str = "",
    ) -> ScheduledCampaign:
        schedule = ScheduledCampaign(
            playbook_name=playbook_name,
            target_agents=target_agents or [],
            agent_tags=agent_tags or [],
            frequency=frequency,
            next_run=start_at or datetime.now(timezone.utc),
            max_runs=max_runs,
            description=description,
        )
        self._schedules[schedule.schedule_id] = schedule
        logger.info(
            "Schedule created: %s (%s, %s)",
            schedule.schedule_id, playbook_name, frequency.value,
        )
        return schedule

    def get_schedule(self, schedule_id: str) -> ScheduledCampaign | None:
        return self._schedules.get(schedule_id)

    def list_schedules(self, active_only: bool = False) -> list[ScheduledCampaign]:
        schedules = list(self._schedules.values())
        if active_only:
            schedules = [s for s in schedules if s.status == ScheduleStatus.ACTIVE]
        return sorted(schedules, key=lambda s: s.next_run or s.created_at)

    def pause_schedule(self, schedule_id: str) -> bool:
        schedule = self._schedules.get(schedule_id)
        if schedule is None or schedule.status != ScheduleStatus.ACTIVE:
            return False
        schedule.status = ScheduleStatus.PAUSED
        logger.info("Schedule paused: %s", schedule_id)
        return True

    def resume_schedule(self, schedule_id: str) -> bool:
        schedule = self._schedules.get(schedule_id)
        if schedule is None or schedule.status != ScheduleStatus.PAUSED:
            return False
        schedule.status = ScheduleStatus.ACTIVE
        if schedule.next_run and schedule.next_run < datetime.now(timezone.utc):
            schedule.next_run = datetime.now(timezone.utc)
        logger.info("Schedule resumed: %s", schedule_id)
        return True

    def delete_schedule(self, schedule_id: str) -> bool:
        if schedule_id not in self._schedules:
            return False
        del self._schedules[schedule_id]
        logger.info("Schedule deleted: %s", schedule_id)
        return True

    def get_due_campaigns(self, now: datetime | None = None) -> list[ScheduledCampaign]:
        now = now or datetime.now(timezone.utc)
        return [s for s in self._schedules.values() if s.is_due(now)]

    def resolve_target_agents(
        self,
        schedule: ScheduledCampaign,
        available_agents: list[dict[str, Any]],
    ) -> list[str]:
        if schedule.target_agents:
            return schedule.target_agents

        if schedule.agent_tags:
            matched = []
            for agent in available_agents:
                agent_tags = set(agent.get("tags", []))
                if agent_tags & set(schedule.agent_tags):
                    matched.append(agent["agent_id"])
            return matched

        return [a["agent_id"] for a in available_agents]

    def format_schedules(self) -> str:
        schedules = self.list_schedules()
        if not schedules:
            return "No scheduled campaigns."

        lines = [
            "Scheduled Campaigns",
            "=" * 70,
            f"{'ID':<10s} {'Playbook':<20s} {'Freq':<10s} {'Status':<10s} {'Next Run':<22s} {'Runs':>5s}",
            "-" * 70,
        ]
        for s in schedules:
            next_str = s.next_run.strftime("%Y-%m-%d %H:%M UTC") if s.next_run else "n/a"
            runs_str = f"{s.run_count}"
            if s.max_runs is not None:
                runs_str += f"/{s.max_runs}"
            lines.append(
                f"{s.schedule_id:<10s} {s.playbook_name:<20s} "
                f"{s.frequency.value:<10s} {s.status.value:<10s} "
                f"{next_str:<22s} {runs_str:>5s}"
            )
        return "\n".join(lines)
