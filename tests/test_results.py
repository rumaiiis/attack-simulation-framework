"""Tests for attack_sim.server.results."""

from datetime import datetime, timedelta, timezone

from attack_sim.common.models import Campaign, CampaignStatus, ExecutionResult, TechniqueResult
from attack_sim.server.results import ResultsAnalyzer


def _make_result(
    tid: str = "T1087.001",
    result: TechniqueResult = TechniqueResult.SUCCESS,
    detected: bool = False,
    offset_seconds: int = 0,
) -> ExecutionResult:
    return ExecutionResult(
        technique_id=tid,
        technique_name=f"Technique {tid}",
        agent_id="agt-01",
        result=result,
        detected=detected,
        timestamp=datetime(2024, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
        + timedelta(seconds=offset_seconds),
    )


def _make_campaign(results: list[ExecutionResult]) -> Campaign:
    c = Campaign(
        campaign_id="test-01",
        playbook_name="test_playbook",
        status=CampaignStatus.COMPLETED,
    )
    c.results = results
    return c


class TestResultsAnalyzer:
    def test_summary_counts(self):
        analyzer = ResultsAnalyzer()
        campaign = _make_campaign([
            _make_result("T1087.001", TechniqueResult.SUCCESS, True, 0),
            _make_result("T1082", TechniqueResult.SUCCESS, False, 10),
            _make_result("T1003.001", TechniqueResult.BLOCKED, True, 20),
            _make_result("T1059.001", TechniqueResult.ERROR, False, 30),
        ])
        summary = analyzer.summary(campaign)
        assert summary["total_results"] == 4
        assert summary["success"] == 2
        assert summary["blocked"] == 1
        assert summary["error"] == 1

    def test_by_tactic_grouping(self):
        analyzer = ResultsAnalyzer()
        campaign = _make_campaign([
            _make_result("T1087.001", TechniqueResult.SUCCESS, True, 0),
            _make_result("T1082", TechniqueResult.SUCCESS, False, 10),
            _make_result("T1003.001", TechniqueResult.BLOCKED, True, 20),
        ])
        by_tactic = analyzer.by_tactic(campaign)
        assert "TA0007" in by_tactic
        assert by_tactic["TA0007"]["total"] == 2
        assert "TA0006" in by_tactic

    def test_detection_gaps(self):
        analyzer = ResultsAnalyzer()
        campaign = _make_campaign([
            _make_result("T1087.001", TechniqueResult.SUCCESS, True, 0),
            _make_result("T1082", TechniqueResult.SUCCESS, False, 10),
            _make_result("T1059.001", TechniqueResult.ERROR, False, 30),
        ])
        gaps = analyzer.detection_gaps(campaign)
        gap_ids = [g["technique_id"] for g in gaps]
        assert "T1082" in gap_ids
        assert "T1059.001" in gap_ids
        assert "T1087.001" not in gap_ids

    def test_timeline_ordering(self):
        analyzer = ResultsAnalyzer()
        campaign = _make_campaign([
            _make_result("T1082", offset_seconds=20),
            _make_result("T1087.001", offset_seconds=0),
            _make_result("T1003.001", offset_seconds=10),
        ])
        timeline = analyzer.timeline(campaign)
        timestamps = [e["timestamp"] for e in timeline]
        assert timestamps == sorted(timestamps)

    def test_empty_campaign(self):
        analyzer = ResultsAnalyzer()
        campaign = _make_campaign([])
        assert analyzer.summary(campaign)["total_results"] == 0
        assert analyzer.by_tactic(campaign) == {}
        assert analyzer.detection_gaps(campaign) == []
        assert analyzer.timeline(campaign) == []

    def test_generate_report_data(self):
        analyzer = ResultsAnalyzer()
        campaign = _make_campaign([
            _make_result("T1087.001", TechniqueResult.SUCCESS, True),
        ])
        data = analyzer.generate_report_data(campaign)
        assert "summary" in data
        assert "by_tactic" in data
        assert "timeline" in data
        assert "detection_gaps" in data
