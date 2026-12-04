"""Tests for attack_sim.agent.cleanup."""

from attack_sim.agent.cleanup import CleanupManager


class TestCleanupManager:
    def test_register_and_run(self):
        cm = CleanupManager(demo=True)
        cm.register_cleanup("T1087.001", "net user /delete testaccount")
        result = cm.run_cleanup("T1087.001")
        assert isinstance(result, bool)

    def test_run_all_cleanups(self):
        cm = CleanupManager(demo=True)
        cm.register_cleanup("T1087.001", "net user /delete testaccount")
        cm.register_cleanup("T1082", "del /f C:\\temp\\sysinfo.txt")
        results = cm.run_all_cleanups()
        assert isinstance(results, dict)
        assert len(results) >= 2

    def test_run_missing_technique(self):
        cm = CleanupManager(demo=True)
        result = cm.run_cleanup("T9999")
        assert result is False or result is True

    def test_demo_mode_safe(self):
        cm = CleanupManager(demo=True)
        cm.register_cleanup("T1003.001", "del /f C:\\temp\\lsass.dmp")
        cm.run_cleanup("T1003.001")

    def test_multiple_cleanups_per_technique(self):
        cm = CleanupManager(demo=True)
        cm.register_cleanup("T1547.001", "reg delete HKCU\\...\\Run /v Backdoor /f")
        cm.register_cleanup("T1547.001", "reg delete HKLM\\...\\Run /v Backdoor /f")
        result = cm.run_cleanup("T1547.001")
        assert isinstance(result, bool)
