"""Cleanup manager for reverting technique side-effects."""

from __future__ import annotations

import logging
import subprocess
from collections import defaultdict

logger = logging.getLogger(__name__)


class CleanupManager:
    def __init__(self, demo: bool = True, command_timeout: int = 60) -> None:
        self.demo = demo
        self.command_timeout = command_timeout
        self._cleanups: dict[str, list[str]] = defaultdict(list)

    def register_cleanup(self, technique_id: str, cleanup_cmd: str) -> None:
        self._cleanups[technique_id].append(cleanup_cmd)
        logger.info("Registered cleanup for %s: %s", technique_id, cleanup_cmd)

    def run_cleanup(self, technique_id: str) -> bool:
        commands = self._cleanups.get(technique_id, [])
        if not commands:
            logger.debug("No cleanup registered for %s", technique_id)
            return True

        all_ok = True
        for cmd in reversed(commands):
            if self.demo:
                logger.info("[DEMO] Would run cleanup for %s: %s", technique_id, cmd)
                continue
            try:
                proc = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=self.command_timeout,
                )
                if proc.returncode != 0:
                    logger.warning(
                        "Cleanup failed for %s: %s (exit %d)",
                        technique_id, cmd, proc.returncode,
                    )
                    all_ok = False
                else:
                    logger.info("Cleanup succeeded for %s: %s", technique_id, cmd)
            except subprocess.TimeoutExpired:
                logger.error("Cleanup timed out for %s: %s", technique_id, cmd)
                all_ok = False
            except Exception as exc:
                logger.error("Cleanup error for %s: %s", technique_id, exc)
                all_ok = False

        del self._cleanups[technique_id]
        return all_ok

    def run_all_cleanups(self) -> dict[str, bool]:
        results: dict[str, bool] = {}
        technique_ids = list(self._cleanups.keys())
        for tid in technique_ids:
            results[tid] = self.run_cleanup(tid)
        return results

    @property
    def pending_count(self) -> int:
        return sum(len(cmds) for cmds in self._cleanups.values())
