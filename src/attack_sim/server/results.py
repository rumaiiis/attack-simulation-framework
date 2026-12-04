"""Analysis and aggregation of campaign execution results."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from attack_sim.common.attack_mapping import TACTIC_ORDER, tactic_name, technique_tactic
from attack_sim.common.models import Campaign, ExecutionResult, TechniqueResult


class ResultsAnalyzer:
    def summary(self, campaign: Campaign) -> dict[str, Any]:
        total = len(campaign.results)
        by_result: dict[str, int] = defaultdict(int)
        for r in campaign.results:
            by_result[r.result.value] += 1
        completed = [r for r in campaign.results if r.result != TechniqueResult.PENDING]
        detected = sum(1 for r in completed if r.detected)
        return {
            "campaign_id": campaign.campaign_id,
            "playbook_name": campaign.playbook_name,
            "status": campaign.status.value,
            "total_results": total,
            "success": by_result.get("success", 0),
            "blocked": by_result.get("blocked", 0),
            "error": by_result.get("error", 0),
            "skipped": by_result.get("skipped", 0),
            "pending": by_result.get("pending", 0),
            "success_rate": round(campaign.success_rate(), 1),
            "detection_rate": round(campaign.detection_rate(), 1),
            "detected_count": detected,
            "undetected_count": len(completed) - detected,
            "duration_seconds": round(campaign.duration_seconds(), 1),
        }

    def by_tactic(self, campaign: Campaign) -> dict[str, dict[str, Any]]:
        tactic_data: dict[str, list[ExecutionResult]] = defaultdict(list)
        for r in campaign.results:
            tid = technique_tactic(r.technique_id)
            if not tid:
                tid = "unknown"
            tactic_data[tid].append(r)

        output: dict[str, dict[str, Any]] = {}
        for tactic_id in TACTIC_ORDER:
            results = tactic_data.get(tactic_id, [])
            if not results:
                continue
            by_result: dict[str, int] = defaultdict(int)
            for r in results:
                by_result[r.result.value] += 1
            detected = sum(1 for r in results if r.detected)
            output[tactic_id] = {
                "name": tactic_name(tactic_id),
                "total": len(results),
                "success": by_result.get("success", 0),
                "blocked": by_result.get("blocked", 0),
                "error": by_result.get("error", 0),
                "detected": detected,
                "techniques": list({r.technique_id for r in results}),
            }

        if "unknown" in tactic_data:
            results = tactic_data["unknown"]
            by_result = defaultdict(int)
            for r in results:
                by_result[r.result.value] += 1
            output["unknown"] = {
                "name": "Unknown",
                "total": len(results),
                "success": by_result.get("success", 0),
                "blocked": by_result.get("blocked", 0),
                "error": by_result.get("error", 0),
                "detected": sum(1 for r in results if r.detected),
                "techniques": list({r.technique_id for r in results}),
            }
        return output

    def timeline(self, campaign: Campaign) -> list[dict[str, Any]]:
        sorted_results = sorted(campaign.results, key=lambda r: r.timestamp)
        entries = []
        for r in sorted_results:
            entries.append({
                "timestamp": r.timestamp.isoformat(),
                "technique_id": r.technique_id,
                "technique_name": r.technique_name,
                "agent_id": r.agent_id,
                "result": r.result.value,
                "duration_ms": r.duration_ms,
                "detected": r.detected,
            })
        return entries

    def detection_gaps(self, campaign: Campaign) -> list[dict[str, Any]]:
        completed = [
            r for r in campaign.results
            if r.result in (TechniqueResult.SUCCESS, TechniqueResult.BLOCKED, TechniqueResult.ERROR)
        ]
        gaps = []
        for r in completed:
            if not r.detected:
                gaps.append({
                    "technique_id": r.technique_id,
                    "technique_name": r.technique_name,
                    "agent_id": r.agent_id,
                    "result": r.result.value,
                    "tactic": tactic_name(technique_tactic(r.technique_id)),
                    "timestamp": r.timestamp.isoformat(),
                })
        return gaps

    def generate_report_data(self, campaign: Campaign) -> dict[str, Any]:
        return {
            "summary": self.summary(campaign),
            "by_tactic": self.by_tactic(campaign),
            "timeline": self.timeline(campaign),
            "detection_gaps": self.detection_gaps(campaign),
        }
