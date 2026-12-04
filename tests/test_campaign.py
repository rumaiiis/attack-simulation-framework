"""Tests for attack_sim.server.campaign."""

import pytest

from attack_sim.common.models import (
    Campaign,
    CampaignStatus,
    ExecutionResult,
    Playbook,
    PlaybookPhase,
    TechniqueResult,
)
from attack_sim.server.agent_manager import AgentManager
from attack_sim.server.campaign import CampaignEngine
from attack_sim.server.models import ServerDB
from attack_sim.server.technique_library import TechniqueLibrary


@pytest.fixture()
def engine(tmp_path):
    db = ServerDB(str(tmp_path / "test.db"))
    lib = TechniqueLibrary()
    mgr = AgentManager(db)
    return CampaignEngine(db, lib, mgr)


@pytest.fixture()
def playbook():
    return Playbook(
        name="test_playbook",
        description="Test",
        phases=[
            PlaybookPhase(name="recon", techniques=["T1087.001", "T1082"], delay_seconds=0),
        ],
    )


class TestCampaignEngine:
    def test_create_campaign(self, engine, playbook):
        campaign = engine.create_campaign(playbook, ["agt-01", "agt-02"])
        assert isinstance(campaign, Campaign)
        assert campaign.playbook_name == "test_playbook"
        assert campaign.target_agents == ["agt-01", "agt-02"]

    def test_start_sets_status(self, engine, playbook):
        campaign = engine.create_campaign(playbook, ["agt-01"])
        result = engine.start_campaign(campaign.campaign_id)
        assert result is True
        updated = engine.get_status(campaign.campaign_id)
        assert updated.status == CampaignStatus.RUNNING
        assert updated.started_at is not None

    def test_record_result(self, engine, playbook):
        campaign = engine.create_campaign(playbook, ["agt-01"])
        engine.start_campaign(campaign.campaign_id)
        result = ExecutionResult(
            technique_id="T1087.001",
            agent_id="agt-01",
            result=TechniqueResult.SUCCESS,
        )
        engine.record_result(campaign.campaign_id, result)
        updated = engine.get_status(campaign.campaign_id)
        assert len(updated.results) == 1

    def test_abort_campaign(self, engine, playbook):
        campaign = engine.create_campaign(playbook, ["agt-01"])
        engine.start_campaign(campaign.campaign_id)
        engine.abort_campaign(campaign.campaign_id)
        updated = engine.get_status(campaign.campaign_id)
        assert updated.status == CampaignStatus.ABORTED

    def test_get_status_pending(self, engine, playbook):
        campaign = engine.create_campaign(playbook, ["agt-01"])
        status = engine.get_status(campaign.campaign_id)
        assert status.status == CampaignStatus.PENDING

    def test_start_already_running_fails(self, engine, playbook):
        campaign = engine.create_campaign(playbook, ["agt-01"])
        engine.start_campaign(campaign.campaign_id)
        result = engine.start_campaign(campaign.campaign_id)
        assert result is False

    def test_get_status_missing(self, engine):
        result = engine.get_status("nonexistent")
        assert result is None
