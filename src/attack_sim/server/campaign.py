"""Campaign execution engine -- coordinates playbook runs against target agents."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from attack_sim.common.models import (
    Campaign,
    CampaignStatus,
    ExecutionResult,
    Playbook,
    PlaybookPhase,
    TechniqueResult,
)
from attack_sim.server.agent_manager import AgentManager
from attack_sim.server.models import ServerDB
from attack_sim.server.technique_library import TechniqueLibrary

logger = logging.getLogger(__name__)


class CampaignEngine:
    def __init__(
        self,
        db: ServerDB,
        technique_lib: TechniqueLibrary,
        agent_manager: AgentManager,
    ) -> None:
        self._db = db
        self._technique_lib = technique_lib
        self._agent_manager = agent_manager
        self._campaigns: dict[str, Campaign] = {}
        self._load_from_db()

    def _load_from_db(self) -> None:
        for campaign in self._db.list_campaigns():
            self._campaigns[campaign.campaign_id] = campaign

    def create_campaign(
        self, playbook: Playbook, target_agents: list[str]
    ) -> Campaign:
        campaign = Campaign(
            campaign_id=str(uuid.uuid4())[:8],
            playbook_name=playbook.name,
            status=CampaignStatus.PENDING,
            target_agents=target_agents,
        )
        self._campaigns[campaign.campaign_id] = campaign
        self._db.save_campaign(campaign)
        logger.info("Campaign created: %s (%s)", campaign.campaign_id, playbook.name)
        return campaign

    def start_campaign(self, campaign_id: str) -> bool:
        campaign = self._campaigns.get(campaign_id)
        if campaign is None:
            return False
        if campaign.status != CampaignStatus.PENDING:
            return False
        campaign.status = CampaignStatus.RUNNING
        campaign.started_at = datetime.now(timezone.utc)
        self._db.save_campaign(campaign)
        logger.info("Campaign started: %s", campaign_id)
        return True

    def execute_phase(self, campaign: Campaign, phase: PlaybookPhase) -> list[ExecutionResult]:
        campaign.current_phase = phase.name
        self._db.save_campaign(campaign)
        results = []
        for technique_id in phase.techniques:
            technique = self._technique_lib.get_technique(technique_id)
            if technique is None:
                for agent_id in campaign.target_agents:
                    result = ExecutionResult(
                        technique_id=technique_id,
                        technique_name="unknown",
                        test_name="N/A",
                        agent_id=agent_id,
                        result=TechniqueResult.SKIPPED,
                        error="Technique not found in library",
                        timestamp=datetime.now(timezone.utc),
                    )
                    results.append(result)
                    self.record_result(campaign.campaign_id, result)
                continue
            for agent_id in campaign.target_agents:
                agent = self._agent_manager.get_agent(agent_id)
                if agent is None or not agent.is_alive():
                    result = ExecutionResult(
                        technique_id=technique_id,
                        technique_name=technique.name,
                        test_name="N/A",
                        agent_id=agent_id,
                        result=TechniqueResult.SKIPPED,
                        error="Agent unavailable",
                        timestamp=datetime.now(timezone.utc),
                    )
                    results.append(result)
                    self.record_result(campaign.campaign_id, result)
                    continue
                self._agent_manager.assign_technique(agent_id, technique_id)
                result = ExecutionResult(
                    technique_id=technique_id,
                    technique_name=technique.name,
                    test_name=technique.atomic_tests[0].name if technique.atomic_tests else "",
                    agent_id=agent_id,
                    result=TechniqueResult.PENDING,
                    timestamp=datetime.now(timezone.utc),
                )
                results.append(result)
                self.record_result(campaign.campaign_id, result)
        return results

    def record_result(self, campaign_id: str, result: ExecutionResult) -> bool:
        campaign = self._campaigns.get(campaign_id)
        if campaign is None:
            return False
        existing = None
        for i, r in enumerate(campaign.results):
            if (
                r.technique_id == result.technique_id
                and r.agent_id == result.agent_id
                and r.result == TechniqueResult.PENDING
            ):
                existing = i
                break
        if existing is not None:
            campaign.results[existing] = result
        else:
            campaign.results.append(result)
        self._db.save_result(campaign_id, result)
        self._db.save_campaign(campaign)
        return True

    def abort_campaign(self, campaign_id: str) -> bool:
        campaign = self._campaigns.get(campaign_id)
        if campaign is None:
            return False
        campaign.status = CampaignStatus.ABORTED
        campaign.completed_at = datetime.now(timezone.utc)
        self._db.save_campaign(campaign)
        logger.info("Campaign aborted: %s", campaign_id)
        return True

    def complete_campaign(self, campaign_id: str) -> bool:
        campaign = self._campaigns.get(campaign_id)
        if campaign is None:
            return False
        campaign.status = CampaignStatus.COMPLETED
        campaign.completed_at = datetime.now(timezone.utc)
        self._db.save_campaign(campaign)
        logger.info("Campaign completed: %s", campaign_id)
        return True

    def get_status(self, campaign_id: str) -> Campaign | None:
        return self._campaigns.get(campaign_id)
