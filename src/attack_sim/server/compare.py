"""Compare two campaign reports to track detection improvement over time."""

from __future__ import annotations

import html
from collections import defaultdict
from typing import Any

from attack_sim.common.models import Campaign, TechniqueResult
from attack_sim.server.results import ResultsAnalyzer


class ReportComparator:
    def compare(
        self,
        baseline: Campaign,
        current: Campaign,
    ) -> dict[str, Any]:
        analyzer = ResultsAnalyzer()
        base_data = analyzer.generate_report_data(baseline)
        curr_data = analyzer.generate_report_data(current)

        base_summary = base_data["summary"]
        curr_summary = curr_data["summary"]

        technique_diff = self._technique_diff(baseline, current)
        tactic_diff = self._tactic_diff(base_data["by_tactic"], curr_data["by_tactic"])

        return {
            "baseline_id": baseline.campaign_id,
            "current_id": current.campaign_id,
            "summary_delta": {
                "success_rate": _delta(base_summary["success_rate"], curr_summary["success_rate"]),
                "detection_rate": _delta(base_summary["detection_rate"], curr_summary["detection_rate"]),
                "total_tests": _delta(base_summary["total_results"], curr_summary["total_results"]),
                "blocked": _delta(base_summary["blocked"], curr_summary["blocked"]),
            },
            "technique_changes": technique_diff,
            "tactic_changes": tactic_diff,
            "new_gaps": self._new_gaps(base_data["detection_gaps"], curr_data["detection_gaps"]),
            "closed_gaps": self._closed_gaps(base_data["detection_gaps"], curr_data["detection_gaps"]),
        }

    def _technique_diff(
        self, baseline: Campaign, current: Campaign
    ) -> list[dict[str, Any]]:
        base_map: dict[str, TechniqueResult] = {}
        for r in baseline.results:
            key = f"{r.technique_id}:{r.agent_id}"
            base_map[key] = r.result

        changes = []
        for r in current.results:
            key = f"{r.technique_id}:{r.agent_id}"
            prev = base_map.get(key)
            if prev is None:
                changes.append({
                    "technique_id": r.technique_id,
                    "technique_name": r.technique_name,
                    "agent_id": r.agent_id,
                    "change": "new",
                    "previous": None,
                    "current": r.result.value,
                    "detected_now": r.detected,
                })
            elif prev != r.result:
                changes.append({
                    "technique_id": r.technique_id,
                    "technique_name": r.technique_name,
                    "agent_id": r.agent_id,
                    "change": "changed",
                    "previous": prev.value,
                    "current": r.result.value,
                    "detected_now": r.detected,
                })
        return changes

    def _tactic_diff(
        self,
        base_tactics: dict[str, Any],
        curr_tactics: dict[str, Any],
    ) -> list[dict[str, Any]]:
        all_tactics = set(base_tactics) | set(curr_tactics)
        diffs = []
        for tactic in sorted(all_tactics):
            base = base_tactics.get(tactic, {})
            curr = curr_tactics.get(tactic, {})
            diffs.append({
                "tactic": tactic,
                "name": curr.get("name") or base.get("name", tactic),
                "success_delta": (curr.get("success", 0) - base.get("success", 0)),
                "blocked_delta": (curr.get("blocked", 0) - base.get("blocked", 0)),
                "detected_delta": (curr.get("detected", 0) - base.get("detected", 0)),
            })
        return diffs

    def _new_gaps(
        self, base_gaps: list[dict], curr_gaps: list[dict]
    ) -> list[dict[str, Any]]:
        base_set = {g["technique_id"] for g in base_gaps}
        return [g for g in curr_gaps if g["technique_id"] not in base_set]

    def _closed_gaps(
        self, base_gaps: list[dict], curr_gaps: list[dict]
    ) -> list[dict[str, Any]]:
        curr_set = {g["technique_id"] for g in curr_gaps}
        return [g for g in base_gaps if g["technique_id"] not in curr_set]

    def generate_comparison_html(
        self, comparison: dict[str, Any], output_path: str
    ) -> str:
        delta = comparison["summary_delta"]
        technique_changes = comparison["technique_changes"]
        new_gaps = comparison["new_gaps"]
        closed_gaps = comparison["closed_gaps"]

        change_rows = ""
        for c in technique_changes:
            color = "#00ff88" if c["change"] == "new" else "#ff8800"
            prev = c["previous"] or "n/a"
            change_rows += (
                f"<tr>"
                f"<td>{_esc(c['technique_id'])}</td>"
                f"<td>{_esc(c['technique_name'])}</td>"
                f"<td>{_esc(c['agent_id'])}</td>"
                f"<td>{_esc(prev)}</td>"
                f"<td style='color:{color}'>{_esc(c['current'])}</td>"
                f"</tr>"
            )
        if not change_rows:
            change_rows = "<tr><td colspan='5' style='text-align:center'>No technique changes</td></tr>"

        gap_section = ""
        if closed_gaps:
            gap_section += "<h3 style='color:#00ff88'>Closed Gaps (detection improved)</h3><ul>"
            for g in closed_gaps:
                gap_section += f"<li>{_esc(g['technique_id'])} - {_esc(g['technique_name'])}</li>"
            gap_section += "</ul>"
        if new_gaps:
            gap_section += "<h3 style='color:#ff4444'>New Gaps (regressions)</h3><ul>"
            for g in new_gaps:
                gap_section += f"<li>{_esc(g['technique_id'])} - {_esc(g['technique_name'])}</li>"
            gap_section += "</ul>"
        if not gap_section:
            gap_section = "<p style='color:#888'>No gap changes between campaigns.</p>"

        page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>Campaign Comparison -- {_esc(comparison['baseline_id'])} vs {_esc(comparison['current_id'])}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#0a0a0a;color:#e0e0e0;font-family:'Segoe UI',system-ui,sans-serif;padding:2rem}}
h1{{color:#4488ff;font-size:1.5rem;margin-bottom:.5rem}}
h2{{color:#e0e0e0;font-size:1.1rem;margin:2rem 0 1rem;border-bottom:1px solid #222;padding-bottom:.5rem}}
h3{{font-size:1rem;margin:1rem 0 .5rem}}
ul{{margin-left:1.5rem;margin-bottom:1rem}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem;margin-bottom:2rem}}
.card{{background:#141414;border:1px solid #222;border-radius:8px;padding:1rem;text-align:center}}
.card .value{{font-size:1.6rem;font-weight:700}}
.card .label{{font-size:.75rem;color:#888;margin-top:.25rem}}
.positive{{color:#00ff88}}
.negative{{color:#ff4444}}
.neutral{{color:#888}}
table{{width:100%;border-collapse:collapse;font-size:.85rem;background:#141414;border-radius:8px;overflow:hidden}}
th{{text-align:left;padding:.5rem;border-bottom:1px solid #222;color:#888}}
td{{padding:.5rem;border-bottom:1px solid #222}}
.footer{{color:#888;font-size:.75rem;margin-top:3rem;text-align:center}}
</style></head><body>
<h1>Campaign Comparison</h1>
<p style="color:#888;margin-bottom:2rem">
Baseline: {_esc(comparison['baseline_id'])} | Current: {_esc(comparison['current_id'])}
</p>

<div class="cards">
{_delta_card("Success Rate", delta["success_rate"])}
{_delta_card("Detection Rate", delta["detection_rate"])}
{_delta_card("Total Tests", delta["total_tests"])}
{_delta_card("Blocked", delta["blocked"])}
</div>

<h2>Technique Changes</h2>
<table>
<thead><tr><th>Technique</th><th>Name</th><th>Agent</th><th>Previous</th><th>Current</th></tr></thead>
<tbody>{change_rows}</tbody>
</table>

<h2>Detection Gap Changes</h2>
{gap_section}

<div class="footer">Attack Simulation Framework -- Comparison Report</div>
</body></html>"""

        from pathlib import Path
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(page)
        return output_path


def _delta(base: float | int, curr: float | int) -> dict[str, Any]:
    diff = curr - base
    pct = ((diff / base) * 100) if base else 0
    return {
        "baseline": base,
        "current": curr,
        "delta": round(diff, 1),
        "delta_pct": round(pct, 1),
    }


def _delta_card(label: str, delta: dict[str, Any]) -> str:
    diff = delta["delta"]
    sign = "+" if diff > 0 else ""
    css = "positive" if diff > 0 else ("negative" if diff < 0 else "neutral")
    return (
        f'<div class="card">'
        f'<div class="value {css}">{sign}{diff}</div>'
        f'<div class="label">{label}: {delta["baseline"]} -> {delta["current"]}</div>'
        f'</div>'
    )


def _esc(val: Any) -> str:
    return html.escape(str(val))
