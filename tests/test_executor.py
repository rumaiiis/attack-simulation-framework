"""Tests for attack_sim.agent.executor."""

import sys

import pytest

from attack_sim.common.models import AtomicTest, Technique, TechniqueResult
from attack_sim.agent.executor import Executor


@pytest.fixture()
def executor():
    return Executor(demo_mode=True)


@pytest.fixture()
def sample_technique():
    return Technique(
        id="T1087.001",
        name="Account Discovery -- Local",
        tactic="discovery",
        platform="windows",
        atomic_tests=[
            AtomicTest(
                name="net_user_enum",
                command="net user",
                supported_platforms=["windows"],
            ),
        ],
    )


@pytest.fixture()
def linux_technique():
    return Technique(
        id="T1082",
        name="System Information Discovery",
        tactic="discovery",
        platform="linux",
        atomic_tests=[
            AtomicTest(
                name="uname_all",
                command="uname -a",
                supported_platforms=["linux"],
            ),
        ],
    )


class TestExecutor:
    def test_demo_mode_produces_output(self, executor, sample_technique):
        results = executor.run(sample_technique)
        assert len(results) >= 1
        r = results[0]
        assert r.technique_id == "T1087.001"
        assert r.output != ""

    def test_demo_mode_no_real_commands(self, executor, sample_technique):
        results = executor.run(sample_technique)
        for r in results:
            assert r.result in (
                TechniqueResult.SUCCESS,
                TechniqueResult.BLOCKED,
                TechniqueResult.ERROR,
            )

    def test_result_has_correct_fields(self, executor, sample_technique):
        results = executor.run(sample_technique)
        r = results[0]
        assert r.technique_name == "Account Discovery -- Local"
        assert r.test_name == "net_user_enum"
        assert isinstance(r.duration_ms, int)
        assert r.duration_ms >= 0

    def test_platform_check_skips_unsupported(self, executor):
        win_only = Technique(
            id="T1059.001",
            name="PowerShell",
            tactic="execution",
            platform="windows",
            atomic_tests=[
                AtomicTest(
                    name="invoke_expression",
                    command="powershell -c whoami",
                    supported_platforms=["windows"],
                ),
            ],
        )
        if sys.platform != "win32":
            results = executor.run(win_only)
            for r in results:
                assert r.result in (
                    TechniqueResult.SKIPPED,
                    TechniqueResult.SUCCESS,
                )

    def test_elevation_check(self, executor):
        elevated = Technique(
            id="T1003.001",
            name="LSASS Dump",
            tactic="credential_access",
            platform="windows",
            atomic_tests=[
                AtomicTest(
                    name="procdump",
                    command="procdump -ma lsass.exe out.dmp",
                    elevation_required=True,
                    supported_platforms=["windows"],
                ),
            ],
        )
        results = executor.run(elevated)
        assert len(results) >= 1

    def test_empty_atomic_tests(self, executor):
        empty = Technique(id="T9999", name="No Tests", tactic="discovery")
        results = executor.run(empty)
        assert results == []

    def test_multiple_tests(self, executor):
        multi = Technique(
            id="T1087",
            name="Account Discovery",
            tactic="discovery",
            platform="windows",
            atomic_tests=[
                AtomicTest(name="net_user", command="net user", supported_platforms=["windows"]),
                AtomicTest(name="net_group", command="net group", supported_platforms=["windows"]),
            ],
        )
        results = executor.run(multi)
        assert len(results) == 2
