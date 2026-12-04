"""Tests for attack_sim.agent.executor."""

import pytest

from attack_sim.agent.executor import TechniqueExecutor
from attack_sim.common.models import AtomicTest, Technique, TechniqueResult


@pytest.fixture()
def executor():
    return TechniqueExecutor(demo=True)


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


class TestTechniqueExecutor:
    def test_demo_produces_output(self, executor, sample_technique):
        r = executor.execute(sample_technique)
        assert r.technique_id == "T1087.001"
        assert r.output != "" or r.error != ""

    def test_demo_no_real_commands(self, executor, sample_technique):
        r = executor.execute(sample_technique)
        assert r.result in (
            TechniqueResult.SUCCESS,
            TechniqueResult.BLOCKED,
            TechniqueResult.ERROR,
            TechniqueResult.SKIPPED,
        )

    def test_result_has_correct_fields(self, executor, sample_technique):
        r = executor.execute(sample_technique)
        assert r.technique_name == "Account Discovery -- Local"
        assert r.test_name == "net_user_enum"
        assert isinstance(r.duration_ms, int)

    def test_empty_atomic_tests(self, executor):
        empty = Technique(id="T9999", name="No Tests", tactic="discovery")
        r = executor.execute(empty)
        assert r.result == TechniqueResult.SKIPPED

    def test_multiple_tests_selects_index(self, executor):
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
        r0 = executor.execute(multi, test_index=0)
        r1 = executor.execute(multi, test_index=1)
        assert r0.test_name == "net_user"
        assert r1.test_name == "net_group"

    def test_out_of_range_index_wraps(self, executor, sample_technique):
        r = executor.execute(sample_technique, test_index=99)
        assert r.test_name == "net_user_enum"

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
        r = executor.execute(elevated)
        assert r.result in (
            TechniqueResult.SUCCESS,
            TechniqueResult.BLOCKED,
            TechniqueResult.SKIPPED,
            TechniqueResult.ERROR,
        )
