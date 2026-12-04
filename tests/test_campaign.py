"""Tests for attack_sim.server.campaign."""

import pytest

from attack_sim.common.models import (
    CampaignStatus,
    ExecutionResult,
    TechniqueResult,
)
from attack_sim.server.campaign import CampaignManager


@pytest.fixture()
def cm(tmp_path):
    return CampaignManager(db_path=str(tmp_path / "test.db"))


class TestCampaignManager:
    def test_create_campaign(self, cm):
        cid = cm.create_campaign(
            playbook_name="lateral_movement_playbook",
            target_agents=["agt-01", "agt-02"],
        )
        assert isinstance(cid, str)
        assert len(cid) > 0

    def test_start_sets_status(self, cm):
        cid = cm.create_campaign(playbook_name="recon_playbook", target_agents=["agt-01"])
        cm.start(cid)
        campaign = cm.get_campaign(cid)
        assert campaign.status == CampaignStatus.RUNNING
        assert campaign.started_at is not None

    def test_record_result(self, cm):
        cid = cm.create_campaign(playbook_name="test_pb", target_agents=["agt-01"])
        cm.start(cid)
        result = ExecutionResult(
            technique_id="T1087.001",
            agent_id="agt-01",
            result=TechniqueResult.SUCCESS,
        )
        cm.record_result(cid, result)
        campaign = cm.get_campaign(cid)
        assert len(campaign.results) == 1
        assert campaign.results[0].technique_id == "T1087.001"

    def test_abort_campaign(self, cm):
        cid = cm.create_campaign(playbook_name="test_pb", target_agents=["agt-01"])
        cm.start(cid)
        cm.abort(cid)
        campaign = cm.get_campaign(cid)
        assert campaign.status == CampaignStatus.ABORTED

    def test_get_status(self, cm):
        cid = cm.create_campaign(playbook_name="test_pb", target_agents=["agt-01"])
        status = cm.get_status(cid)
        assert status == CampaignStatus.PENDING

    def test_phase_tracking(self, cm):
        cid = cm.create_campaign(playbook_name="phased_pb", target_agents=["agt-01"])
        cm.start(cid)
        cm.set_phase(cid, "reconnaissance")
        campaign = cm.get_campaign(cid)
        assert campaign.current_phase == "reconnaissance"

    def test_get_campaign_missing(self, cm):
        result = cm.get_campaign("nonexistent")
        assert result is None
