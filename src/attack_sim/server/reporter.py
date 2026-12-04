"""Generates HTML reports with inline SVG charts for campaign results."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from attack_sim.common.attack_mapping import TACTIC_ORDER, tactic_name
from attack_sim.common.models import Campaign


class ReportGenerator:
    BG = "#0a0a0a"
    BG_CARD = "#141414"
    BORDER = "#222222"
    TEXT = "#e0e0e0"
    TEXT_DIM = "#888888"
    GREEN = "#00ff88"
    ORANGE = "#ff8800"
    RED = "#ff4444"
    BLUE = "#4488ff"
    PURPLE = "#aa66ff"

    def generate(
        self,
        campaign: Campaign,
        results_data: dict[str, Any],
        output_path: str,
    ) -> str:
        summary = results_data["summary"]
        by_tactic = results_data["by_tactic"]
        timeline = results_data["timeline"]
        detection_gaps = results_data["detection_gaps"]

        gantt_svg = self._gantt_chart(timeline, summary)
        heatmap_svg = self._heatmap_chart(by_tactic)
        bar_svg = self._results_bar_chart(by_tactic)
        donut_svg = self._detection_donut(summary)

        page = self._build_html(campaign, summary, by_tactic, detection_gaps,
                                gantt_svg, heatmap_svg, bar_svg, donut_svg)

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(page)
        return output_path

    def _build_html(
        self,
        campaign: Campaign,
        summary: dict[str, Any],
        by_tactic: dict[str, Any],
        detection_gaps: list[dict[str, Any]],
        gantt_svg: str,
        heatmap_svg: str,
        bar_svg: str,
        donut_svg: str,
    ) -> str:
        gap_rows = ""
        for g in detection_gaps:
            gap_rows += (
                f"<tr>"
                f"<td>{_esc(g['technique_id'])}</td>"
                f"<td>{_esc(g['technique_name'])}</td>"
                f"<td>{_esc(g['tactic'])}</td>"
                f"<td>{_esc(g['agent_id'])}</td>"
                f"<td style='color:{self.ORANGE}'>{_esc(g['result'])}</td>"
                f"</tr>"
            )
        if not gap_rows:
            gap_rows = "<tr><td colspan='5' style='text-align:center'>No detection gaps found</td></tr>"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Campaign Report -- {_esc(campaign.campaign_id)}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:{self.BG};color:{self.TEXT};font-family:'Segoe UI',system-ui,sans-serif;padding:2rem}}
h1{{color:{self.GREEN};font-size:1.6rem;margin-bottom:.5rem}}
h2{{color:{self.TEXT};font-size:1.2rem;margin:2rem 0 1rem;border-bottom:1px solid {self.BORDER};padding-bottom:.5rem}}
.meta{{color:{self.TEXT_DIM};font-size:.85rem;margin-bottom:2rem}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:1rem;margin-bottom:2rem}}
.card{{background:{self.BG_CARD};border:1px solid {self.BORDER};border-radius:8px;padding:1rem;text-align:center}}
.card .value{{font-size:1.8rem;font-weight:700;color:{self.GREEN}}}
.card .label{{font-size:.75rem;color:{self.TEXT_DIM};margin-top:.25rem}}
.chart-container{{background:{self.BG_CARD};border:1px solid {self.BORDER};
border-radius:8px;padding:1.5rem;margin-bottom:2rem;overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:.85rem}}
th{{text-align:left;padding:.5rem;border-bottom:1px solid {self.BORDER};color:{self.TEXT_DIM}}}
td{{padding:.5rem;border-bottom:1px solid {self.BORDER}}}
.footer{{color:{self.TEXT_DIM};font-size:.75rem;margin-top:3rem;
text-align:center;border-top:1px solid {self.BORDER};padding-top:1rem}}
</style>
</head>
<body>
<h1>Campaign Report</h1>
<div class="meta">
Campaign: {_esc(campaign.campaign_id)} |
Playbook: {_esc(campaign.playbook_name)} |
Status: {_esc(summary['status'])} |
Duration: {summary['duration_seconds']}s
</div>

<div class="cards">
<div class="card"><div class="value">{summary['total_results']}</div>
<div class="label">Total Tests</div></div>
<div class="card"><div class="value" style="color:{self.GREEN}">
{summary['success']}</div><div class="label">Successful</div></div>
<div class="card"><div class="value" style="color:{self.ORANGE}">
{summary['blocked']}</div><div class="label">Blocked</div></div>
<div class="card"><div class="value" style="color:{self.RED}">
{summary['error']}</div><div class="label">Errors</div></div>
<div class="card"><div class="value">
{summary['success_rate']}%</div><div class="label">Success Rate</div></div>
<div class="card"><div class="value" style="color:{self.BLUE}">
{summary['detection_rate']}%</div><div class="label">Detection Rate</div></div>
</div>

<h2>Campaign Timeline</h2>
<div class="chart-container">{gantt_svg}</div>

<h2>ATT&amp;CK Heatmap</h2>
<div class="chart-container">{heatmap_svg}</div>

<h2>Results by Tactic</h2>
<div class="chart-container">{bar_svg}</div>

<h2>Detection Coverage</h2>
<div class="chart-container" style="max-width:400px;margin-left:auto;margin-right:auto">{donut_svg}</div>

<h2>Detection Gaps</h2>
<div class="chart-container">
<table>
<thead><tr><th>Technique ID</th><th>Name</th><th>Tactic</th><th>Agent</th><th>Result</th></tr></thead>
<tbody>{gap_rows}</tbody>
</table>
</div>

<div class="footer">
Attack Simulation Framework -- Campaign Report --
campaign {_esc(campaign.campaign_id)}
</div>
</body>
</html>"""

    def _gantt_chart(self, timeline: list[dict[str, Any]], summary: dict[str, Any]) -> str:
        if not timeline:
            return (
                '<svg width="600" height="60"><text x="300" y="30" '
                'text-anchor="middle" fill="#888">No timeline data</text></svg>'
            )

        bar_h = 28
        pad = 40
        label_w = 160
        chart_w = 600
        total_w = label_w + chart_w + pad

        unique_techniques = []
        seen = set()
        for entry in timeline:
            key = entry["technique_id"]
            if key not in seen:
                seen.add(key)
                unique_techniques.append(entry)

        total_h = pad + len(unique_techniques) * (bar_h + 6) + pad
        svg = f'<svg width="{total_w}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">'

        for i, entry in enumerate(unique_techniques):
            y = pad + i * (bar_h + 6)
            duration = max(entry.get("duration_ms", 100), 100)
            max_dur = max(e.get("duration_ms", 100) for e in timeline) or 1
            bar_w = max(int((duration / max(max_dur, 1)) * (chart_w - 40)), 20)

            color = self.GREEN
            if entry["result"] == "blocked":
                color = self.ORANGE
            elif entry["result"] == "error":
                color = self.RED
            elif entry["result"] == "pending":
                color = self.TEXT_DIM
            elif entry["result"] == "skipped":
                color = self.PURPLE

            label = f'{entry["technique_id"]}'
            svg += (
                f'<text x="{label_w - 8}" y="{y + bar_h // 2 + 4}" '
                f'text-anchor="end" fill="{self.TEXT}" font-size="11" font-family="monospace">'
                f'{_esc(label)}</text>'
            )
            svg += (
                f'<rect x="{label_w}" y="{y}" width="{bar_w}" height="{bar_h}" '
                f'rx="4" fill="{color}" opacity="0.85"/>'
            )
            svg += (
                f'<text x="{label_w + bar_w + 6}" y="{y + bar_h // 2 + 4}" '
                f'fill="{self.TEXT_DIM}" font-size="10">{duration}ms</text>'
            )

        svg += "</svg>"
        return svg

    def _heatmap_chart(self, by_tactic: dict[str, Any]) -> str:
        tactics = [t for t in TACTIC_ORDER if t in by_tactic]
        if not tactics:
            return (
                '<svg width="600" height="60"><text x="300" y="30" '
                'text-anchor="middle" fill="#888">No tactic data</text></svg>'
            )

        col_w = 80
        row_h = 60
        pad = 20
        label_h = 60
        total_w = pad + len(tactics) * col_w + pad
        total_h = label_h + row_h + pad

        svg = f'<svg width="{total_w}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">'

        for i, tid in enumerate(tactics):
            x = pad + i * col_w
            data = by_tactic[tid]
            total = data["total"]
            success = data["success"]
            blocked = data["blocked"]

            if total == 0:
                color = self.BORDER
            elif success == total:
                color = self.GREEN
            elif blocked > 0 and success == 0:
                color = self.ORANGE
            elif data.get("error", 0) > 0:
                color = self.RED
            else:
                color = self.BLUE

            svg += (
                f'<rect x="{x + 2}" y="{label_h}" width="{col_w - 4}" height="{row_h - 4}" '
                f'rx="4" fill="{color}" opacity="0.7"/>'
            )
            svg += (
                f'<text x="{x + col_w // 2}" y="{label_h + row_h // 2 + 4}" '
                f'text-anchor="middle" fill="{self.BG}" font-size="14" font-weight="700">'
                f'{success}/{total}</text>'
            )
            short_name = tactic_name(tid)
            if len(short_name) > 12:
                short_name = short_name[:11] + ".."
            svg += (
                f'<text x="{x + col_w // 2}" y="{label_h - 8}" text-anchor="middle" '
                f'fill="{self.TEXT_DIM}" font-size="9" transform="rotate(-30 {x + col_w // 2} {label_h - 8})">'
                f'{_esc(short_name)}</text>'
            )

        svg += "</svg>"
        return svg

    def _results_bar_chart(self, by_tactic: dict[str, Any]) -> str:
        tactics = [t for t in TACTIC_ORDER if t in by_tactic]
        if not tactics:
            return (
                '<svg width="600" height="60"><text x="300" y="30" '
                'text-anchor="middle" fill="#888">No results data</text></svg>'
            )

        bar_w = 50
        gap = 20
        pad = 60
        label_h = 50
        chart_h = 200
        total_w = pad + len(tactics) * (bar_w + gap) + pad
        total_h = chart_h + label_h + pad

        max_total = max((by_tactic[t]["total"] for t in tactics), default=1) or 1

        svg = f'<svg width="{total_w}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">'

        svg += (
            f'<line x1="{pad}" y1="{chart_h}" x2="{total_w - pad}" y2="{chart_h}" '
            f'stroke="{self.BORDER}" stroke-width="1"/>'
        )

        for i, tid in enumerate(tactics):
            x = pad + i * (bar_w + gap)
            data = by_tactic[tid]
            success = data["success"]
            blocked = data["blocked"]
            error = data.get("error", 0)

            y_offset = chart_h
            for count, color in [
                (success, self.GREEN),
                (blocked, self.ORANGE),
                (error, self.RED),
            ]:
                if count <= 0:
                    continue
                h = max(int((count / max_total) * (chart_h - 20)), 4)
                y_offset -= h
                svg += (
                    f'<rect x="{x}" y="{y_offset}" width="{bar_w}" height="{h}" '
                    f'rx="2" fill="{color}" opacity="0.85"/>'
                )

            short = tactic_name(tid)
            if len(short) > 8:
                short = short[:7] + ".."
            svg += (
                f'<text x="{x + bar_w // 2}" y="{chart_h + 20}" text-anchor="middle" '
                f'fill="{self.TEXT_DIM}" font-size="9" '
                f'transform="rotate(-30 {x + bar_w // 2} {chart_h + 20})">'
                f'{_esc(short)}</text>'
            )

        legend_y = total_h - 10
        for li, (label, color) in enumerate([
            ("Success", self.GREEN), ("Blocked", self.ORANGE), ("Error", self.RED)
        ]):
            lx = pad + li * 100
            svg += f'<rect x="{lx}" y="{legend_y - 8}" width="10" height="10" fill="{color}" rx="2"/>'
            svg += f'<text x="{lx + 14}" y="{legend_y}" fill="{self.TEXT_DIM}" font-size="10">{label}</text>'

        svg += "</svg>"
        return svg

    def _detection_donut(self, summary: dict[str, Any]) -> str:
        detected = summary.get("detected_count", 0)
        undetected = summary.get("undetected_count", 0)
        total = detected + undetected

        cx, cy, r = 150, 150, 100
        inner_r = 60
        svg = '<svg width="300" height="320" xmlns="http://www.w3.org/2000/svg">'

        if total == 0:
            svg += (
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                f'stroke="{self.BORDER}" stroke-width="{r - inner_r}"/>'
            )
            svg += (
                f'<text x="{cx}" y="{cy}" text-anchor="middle" '
                f'fill="{self.TEXT_DIM}" font-size="14">No data</text>'
            )
        else:
            detected_pct = detected / total
            undetected_pct = undetected / total

            if detected_pct >= 1.0:
                svg += (
                    f'<circle cx="{cx}" cy="{cy}" r="{(r + inner_r) / 2}" fill="none" '
                    f'stroke="{self.GREEN}" stroke-width="{r - inner_r}"/>'
                )
            elif undetected_pct >= 1.0:
                svg += (
                    f'<circle cx="{cx}" cy="{cy}" r="{(r + inner_r) / 2}" fill="none" '
                    f'stroke="{self.RED}" stroke-width="{r - inner_r}"/>'
                )
            else:
                svg += self._donut_arc(cx, cy, r, inner_r, 0, detected_pct, self.GREEN)
                svg += self._donut_arc(cx, cy, r, inner_r, detected_pct, 1.0, self.RED)

            svg += (
                f'<text x="{cx}" y="{cy - 6}" text-anchor="middle" '
                f'fill="{self.TEXT}" font-size="22" font-weight="700">'
                f'{round(detected_pct * 100)}%</text>'
            )
            svg += (
                f'<text x="{cx}" y="{cy + 14}" text-anchor="middle" '
                f'fill="{self.TEXT_DIM}" font-size="11">detected</text>'
            )

        svg += (
            f'<rect x="80" y="280" width="12" height="12" rx="2" fill="{self.GREEN}"/>'
            f'<text x="98" y="291" fill="{self.TEXT_DIM}" font-size="11">Detected ({detected})</text>'
            f'<rect x="200" y="280" width="12" height="12" rx="2" fill="{self.RED}"/>'
            f'<text x="218" y="291" fill="{self.TEXT_DIM}" font-size="11">Missed ({undetected})</text>'
        )
        svg += "</svg>"
        return svg

    def _donut_arc(
        self, cx: float, cy: float, r: float, inner_r: float,
        start_pct: float, end_pct: float, color: str,
    ) -> str:
        import math
        start_angle = start_pct * 2 * math.pi - math.pi / 2
        end_angle = end_pct * 2 * math.pi - math.pi / 2
        large = 1 if (end_pct - start_pct) > 0.5 else 0

        ox1 = cx + r * math.cos(start_angle)
        oy1 = cy + r * math.sin(start_angle)
        ox2 = cx + r * math.cos(end_angle)
        oy2 = cy + r * math.sin(end_angle)
        ix1 = cx + inner_r * math.cos(end_angle)
        iy1 = cy + inner_r * math.sin(end_angle)
        ix2 = cx + inner_r * math.cos(start_angle)
        iy2 = cy + inner_r * math.sin(start_angle)

        d = (
            f"M {ox1:.1f} {oy1:.1f} "
            f"A {r} {r} 0 {large} 1 {ox2:.1f} {oy2:.1f} "
            f"L {ix1:.1f} {iy1:.1f} "
            f"A {inner_r} {inner_r} 0 {large} 0 {ix2:.1f} {iy2:.1f} Z"
        )
        return f'<path d="{d}" fill="{color}" opacity="0.85"/>'


def _esc(val: Any) -> str:
    return html.escape(str(val))
