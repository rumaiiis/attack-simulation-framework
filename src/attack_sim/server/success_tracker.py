"""Track technique success rates across campaigns over time."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from attack_sim.common.attack_mapping import tactic_name, technique_tactic
from attack_sim.common.models import Campaign, TechniqueResult


@dataclass
class TechniqueStats:
    technique_id: str = ""
    technique_name: str = ""
    total_runs: int = 0
    success: int = 0
    blocked: int = 0
    error: int = 0
    detected: int = 0
    campaigns: list[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        return (self.success / self.total_runs * 100) if self.total_runs else 0.0

    @property
    def detection_rate(self) -> float:
        completed = self.success + self.blocked + self.error
        return (self.detected / completed * 100) if completed else 0.0

    @property
    def block_rate(self) -> float:
        return (self.blocked / self.total_runs * 100) if self.total_runs else 0.0


class SuccessTracker:
    def __init__(self) -> None:
        self._campaigns: list[Campaign] = []

    def add_campaign(self, campaign: Campaign) -> None:
        self._campaigns.append(campaign)

    def add_campaigns(self, campaigns: list[Campaign]) -> None:
        self._campaigns.extend(campaigns)

    def technique_stats(self) -> dict[str, TechniqueStats]:
        stats: dict[str, TechniqueStats] = {}
        for campaign in self._campaigns:
            for r in campaign.results:
                if r.technique_id not in stats:
                    stats[r.technique_id] = TechniqueStats(
                        technique_id=r.technique_id,
                        technique_name=r.technique_name,
                    )
                s = stats[r.technique_id]
                s.total_runs += 1
                if r.result == TechniqueResult.SUCCESS:
                    s.success += 1
                elif r.result == TechniqueResult.BLOCKED:
                    s.blocked += 1
                elif r.result == TechniqueResult.ERROR:
                    s.error += 1
                if r.detected:
                    s.detected += 1
                if campaign.campaign_id not in s.campaigns:
                    s.campaigns.append(campaign.campaign_id)
        return stats

    def tactic_summary(self) -> dict[str, dict[str, Any]]:
        stats = self.technique_stats()
        tactic_data: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"total": 0, "success": 0, "blocked": 0, "detected": 0, "techniques": set()}
        )
        for tech_id, s in stats.items():
            tactic_id = technique_tactic(tech_id)
            if not tactic_id:
                tactic_id = "unknown"
            td = tactic_data[tactic_id]
            td["total"] += s.total_runs
            td["success"] += s.success
            td["blocked"] += s.blocked
            td["detected"] += s.detected
            td["techniques"].add(tech_id)

        output = {}
        for tactic_id, td in sorted(tactic_data.items()):
            output[tactic_id] = {
                "name": tactic_name(tactic_id),
                "total": td["total"],
                "success": td["success"],
                "blocked": td["blocked"],
                "detected": td["detected"],
                "success_rate": round(td["success"] / td["total"] * 100, 1) if td["total"] else 0,
                "detection_rate": round(td["detected"] / td["total"] * 100, 1) if td["total"] else 0,
                "technique_count": len(td["techniques"]),
            }
        return output

    def trend_data(self) -> list[dict[str, Any]]:
        entries = []
        def _sort_key(c):  # type: ignore[no-untyped-def]
            return c.started_at or c.completed_at or datetime.min
        for campaign in sorted(self._campaigns, key=_sort_key):
            total = len(campaign.results)
            if total == 0:
                continue
            success = sum(1 for r in campaign.results if r.result == TechniqueResult.SUCCESS)
            blocked = sum(1 for r in campaign.results if r.result == TechniqueResult.BLOCKED)
            detected = sum(1 for r in campaign.results if r.detected)
            entries.append({
                "campaign_id": campaign.campaign_id,
                "playbook": campaign.playbook_name,
                "total": total,
                "success": success,
                "blocked": blocked,
                "detected": detected,
                "success_rate": round(success / total * 100, 1),
                "detection_rate": round(detected / total * 100, 1) if total else 0,
                "started_at": campaign.started_at.isoformat() if campaign.started_at else None,
            })
        return entries

    def most_blocked(self, top_n: int = 10) -> list[TechniqueStats]:
        stats = self.technique_stats()
        ranked = sorted(stats.values(), key=lambda s: s.block_rate, reverse=True)
        return ranked[:top_n]

    def least_detected(self, top_n: int = 10) -> list[TechniqueStats]:
        stats = self.technique_stats()
        with_runs = [s for s in stats.values() if s.total_runs > 0]
        ranked = sorted(with_runs, key=lambda s: s.detection_rate)
        return ranked[:top_n]

    def format_summary(self) -> str:
        stats = self.technique_stats()
        tactic_sum = self.tactic_summary()
        trend = self.trend_data()

        lines = [
            "Technique Success Rate Summary",
            "=" * 60,
            f"Campaigns analyzed: {len(self._campaigns)}",
            f"Unique techniques: {len(stats)}",
            "",
            f"{'Technique':<16s} {'Runs':>5s} {'Success':>8s} {'Blocked':>8s} {'Detect':>8s}",
            "-" * 60,
        ]
        for tid in sorted(stats):
            s = stats[tid]
            lines.append(
                f"{tid:<16s} {s.total_runs:>5d} "
                f"{s.success_rate:>6.1f}% {s.block_rate:>6.1f}% {s.detection_rate:>6.1f}%"
            )

        lines.extend(["", "Tactic Summary", "-" * 60])
        for tactic_id, td in sorted(tactic_sum.items()):
            lines.append(
                f"  {td['name']:<25s} "
                f"success={td['success_rate']:>5.1f}%  detect={td['detection_rate']:>5.1f}%  "
                f"techniques={td['technique_count']}"
            )

        if trend:
            lines.extend(["", "Campaign Trend", "-" * 60])
            for t in trend:
                lines.append(
                    f"  {t['campaign_id']}  {t['playbook']:<20s} "
                    f"success={t['success_rate']:>5.1f}%  detect={t['detection_rate']:>5.1f}%"
                )

        return "\n".join(lines)
