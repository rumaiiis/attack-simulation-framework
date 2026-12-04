"""Tests for attack_sim.agent.cleanup."""

import pytest

from attack_sim.agent.cleanup import CleanupManager


@pytest.fixture()
def cleanup():
    return CleanupManager(demo_mode=True)


class TestCleanupManager:
    def test_register_and_run(self, cleanup):
        executed = []
        cleanup.register("step_a", lambda: executed.append("a"))
        cleanup.run("step_a")
        assert executed == ["a"]

    def test_lifo_order(self, cleanup):
        order = []
        cleanup.register("first", lambda: order.append("first"))
        cleanup.register("second", lambda: order.append("second"))
        cleanup.register("third", lambda: order.append("third"))
        cleanup.run_all()
        assert order == ["third", "second", "first"]

    def test_run_all_clears_registry(self, cleanup):
        cleanup.register("x", lambda: None)
        cleanup.run_all()
        cleanup.run_all()

    def test_demo_mode_safe(self, cleanup):
        cleanup.register("demo_step", lambda: None)
        cleanup.run("demo_step")

    def test_register_multiple_independent(self, cleanup):
        results = {"a": False, "b": False}
        cleanup.register("a", lambda: results.update({"a": True}))
        cleanup.register("b", lambda: results.update({"b": True}))
        cleanup.run("a")
        assert results["a"] is True
        assert results["b"] is False
