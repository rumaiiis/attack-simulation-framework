"""Tests for attack_sim.server.results."""

from datetime import datetime, timedelta, timezone

import pytest

from attack_sim.common.models import ExecutionResult, TechniqueResult
from attack_sim.server.results import ResultStore


def _make_result(
    tid: str = "T1087.001",
    tactic: str = "discovery",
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


@pytest.fixture()
def store():
    s = ResultStore()
    s.add(_make_result("T1087.001", "discovery", TechniqueResult.SUCCESS, True, 0))
    s.add(_make_result("T1082", "discovery", TechniqueResult.SUCCESS, False, 10))
    s.add(_make_result("T1003.001", "credential_access", TechniqueResult.BLOCKED, True, 20))
    s.add(_make_result("T1059.001", "execution", TechniqueResult.ERROR, False, 30))
    return s


class TestResultStore:
    def test_summary_counts(self, store):
        summary = store.summary()
        assert summary["total"] == 4
        assert summary["success"] == 2
        assert summary["blocked"] == 1
        assert summary["error"] == 1

    def test_by_tactic_grouping(self, store):
        by_tactic = store.by_tactic()
        assert "discovery" in by_tactic
        assert len(by_tactic["discovery"]) == 2
        assert "credential_access" in by_tactic
        assert len(by_tactic["credential_access"]) == 1

    def test_detection_gaps(self, store):
        gaps = store.detection_gaps()
        gap_ids = [r.technique_id for r in gaps]
        assert "T1082" in gap_ids
        assert "T1059.001" in gap_ids
        assert "T1087.001" not in gap_ids

    def test_timeline_ordering(self, store):
        timeline = store.timeline()
        timestamps = [r.timestamp for r in timeline]
        assert timestamps == sorted(timestamps)

    def test_empty_store(self):
        s = ResultStore()
        assert s.summary()["total"] == 0
        assert s.by_tactic() == {}
        assert s.detection_gaps() == []
        assert s.timeline() == []

    def test_add_increments_count(self):
        s = ResultStore()
        s.add(_make_result())
        assert s.summary()["total"] == 1
        s.add(_make_result("T1082"))
        assert s.summary()["total"] == 2
