"""Tests for the exercise report generator."""

from __future__ import annotations

import os
import tempfile

from attack_sim.server.exercise_report import (
    EngagementMeta,
    ExerciseReportGenerator,
    TestCaseResult,
    generate_demo_cases,
    generate_demo_report,
)


class TestDemoCases:
    def test_generates_144_cases(self) -> None:
        cases = generate_demo_cases()
        assert len(cases) == 144

    def test_covers_13_phases(self) -> None:
        cases = generate_demo_cases()
        phases = {c.phase for c in cases}
        assert len(phases) == 13

    def test_outcome_distribution(self) -> None:
        cases = generate_demo_cases()
        blocked = sum(1 for c in cases if c.outcome_edr == "Blocked")
        alerted = sum(1 for c in cases if c.outcome_edr == "Alerted")
        not_det = sum(1 for c in cases if c.outcome_edr == "Not Detected")
        assert blocked + alerted + not_det == 144
        assert blocked > 80
        assert alerted > 30
        assert not_det < 10

    def test_all_have_siem_alerted(self) -> None:
        cases = generate_demo_cases()
        assert all(c.outcome_siem == "Alerted" for c in cases)

    def test_deterministic_seed(self) -> None:
        a = generate_demo_cases(seed=99)
        b = generate_demo_cases(seed=99)
        assert [c.outcome_edr for c in a] == [c.outcome_edr for c in b]

    def test_test_numbers_sequential(self) -> None:
        cases = generate_demo_cases()
        assert [c.test_number for c in cases] == list(range(1, 145))


class TestExerciseReportGenerator:
    def test_generates_html_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "report.html")
            gen = ExerciseReportGenerator()
            cases = generate_demo_cases()
            meta = EngagementMeta(client_name="TestCorp")
            result = gen.generate(cases, meta, path)
            assert os.path.exists(result)
            with open(result) as f:
                html = f.read()
            assert "<!DOCTYPE html>" in html
            assert "TestCorp" in html

    def test_contains_all_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "report.html")
            gen = ExerciseReportGenerator()
            cases = generate_demo_cases()
            meta = EngagementMeta()
            gen.generate(cases, meta, path)
            with open(path) as f:
                html = f.read()
            assert "1.0 Introduction" in html
            assert "2.0 Methodology" in html
            assert "3.0 Attack Simulation Scorecard" in html
            assert "4.0 Key Metrics" in html
            assert "5.0 Overall Evaluation Summary" in html
            assert "6.0 Attack Simulation -- Operator Log" in html
            assert "Appendix A" in html
            assert "Appendix B" in html

    def test_contains_svg_charts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "report.html")
            gen = ExerciseReportGenerator()
            cases = generate_demo_cases()
            meta = EngagementMeta()
            gen.generate(cases, meta, path)
            with open(path) as f:
                html = f.read()
            assert "<svg" in html
            assert "</svg>" in html

    def test_scorecard_has_technique_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "report.html")
            gen = ExerciseReportGenerator()
            cases = generate_demo_cases()
            meta = EngagementMeta()
            gen.generate(cases, meta, path)
            with open(path) as f:
                html = f.read()
            assert "T1566.001" in html
            assert "T1003.001" in html
            assert "T1486" in html


class TestGenerateDemoReport:
    def test_convenience_function(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "demo.html")
            result = generate_demo_report(
                client_name="Acme Corp",
                output_path=path,
            )
            assert os.path.exists(result)
            with open(result) as f:
                html = f.read()
            assert "Acme Corp" in html
            assert len(html) > 100000
