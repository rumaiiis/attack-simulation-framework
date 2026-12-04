"""Technique executor with demo and real execution modes."""

from __future__ import annotations

import logging
import os
import platform
import random
import subprocess
import time
from datetime import datetime, timezone

from attack_sim.common.models import (
    AtomicTest,
    ExecutionResult,
    Technique,
    TechniqueResult,
)

logger = logging.getLogger(__name__)

DEMO_OUTPUTS: dict[str, str] = {
    "T1087.001": (
        "User accounts for \\\\YOURHOST-WS01:\n"
        "-------------------------------------------------------------------------------\n"
        "Administrator            DefaultAccount           Guest\n"
        "youruser                 svc_backup               WDAGUtilityAccount\n"
        "The command completed successfully."
    ),
    "T1087.002": (
        "Group name     Domain Admins\n"
        "Comment        Designated administrators of the domain\n\n"
        "Members\n"
        "-------------------------------------------------------------------------------\n"
        "Administrator\n"
        "youruser.admin\n"
        "The command completed successfully."
    ),
    "T1082": (
        "Host Name:                 YOURHOST-WS01\n"
        "OS Name:                   Microsoft Windows 10 Enterprise\n"
        "OS Version:                10.0.19045 N/A Build 19045\n"
        "System Manufacturer:       Dell Inc.\n"
        "System Model:              OptiPlex 7080\n"
        "Total Physical Memory:     16,384 MB\n"
        "Available Physical Memory: 8,192 MB"
    ),
    "T1018": (
        "Server Name     Remark\n"
        "-------------------------------------------------------------------------------\n"
        "\\\\YOURHOST-DC01    Domain Controller\n"
        "\\\\YOURHOST-FS01    File Server\n"
        "\\\\YOURHOST-WS01    Workstation\n"
        "\\\\YOURHOST-WS02    Workstation\n"
        "The command completed with one or more errors."
    ),
    "T1003.001": (
        "mimikatz # sekurlsa::logonpasswords\n"
        "Authentication Id : 0 ; 996 (00000000:000003e4)\n"
        "Session           : Service from 0\n"
        "User Name         : YOURHOST-WS01$\n"
        "Domain            : YOURHOST\n"
        "Logon Server      : (null)\n"
        "SID               : S-1-5-20\n"
        "        msv :\n"
        "         [00000003] Primary\n"
        "         * Username : youruser\n"
        "         * Domain   : YOURHOST\n"
        "         * NTLM     : ********************************"
    ),
    "T1059.001": (
        "Directory: C:\\Users\\youruser\\Documents\n\n"
        "Mode                 LastWriteTime         Length Name\n"
        "----                 -------------         ------ ----\n"
        "-a----        11/15/2024   9:30 AM          12345 report.docx\n"
        "-a----        11/14/2024   2:15 PM           8901 notes.txt"
    ),
    "T1021.002": (
        "Status Local   Remote                    Network\n"
        "-------------------------------------------------------------------------------\n"
        "OK     H:        \\\\YOURHOST-FS01\\shared   Microsoft Windows Network\n"
        "The command completed successfully."
    ),
    "T1070.001": (
        "SUCCESS: The operation completed successfully.\n"
        "Cleared: Security, System, Application event logs"
    ),
    "T1105": (
        "[*] Downloading payload from 198.51.100.20:443\n"
        "[+] Downloaded 45,056 bytes to C:\\Users\\youruser\\AppData\\Local\\Temp\\update.exe\n"
        "[+] Transfer complete"
    ),
    "T1547.001": (
        "The operation completed successfully.\n"
        "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run\n"
        "    Updater    REG_SZ    C:\\Users\\youruser\\AppData\\Local\\Temp\\update.exe"
    ),
}

DEFAULT_DEMO_OUTPUT = (
    "[*] Executing technique simulation\n"
    "[+] Operation completed successfully\n"
    "[*] Duration: {duration}ms"
)


class TechniqueExecutor:
    def __init__(self, demo: bool = True, command_timeout: int = 120) -> None:
        self.demo = demo
        self.command_timeout = command_timeout

    def execute(
        self, technique: Technique, test_index: int = 0, demo: bool | None = None
    ) -> ExecutionResult:
        use_demo = demo if demo is not None else self.demo
        if not technique.atomic_tests:
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name="(none)",
                result=TechniqueResult.SKIPPED,
                error="No atomic tests defined",
            )

        if test_index >= len(technique.atomic_tests):
            test_index = 0

        test = technique.atomic_tests[test_index]

        if not self._check_platform(technique, test):
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name=test.name,
                result=TechniqueResult.SKIPPED,
                error=f"Platform {platform.system().lower()} not in {test.supported_platforms}",
            )

        if use_demo:
            return self._execute_demo(technique, test)
        return self._execute_real(technique, test)

    def _check_platform(self, technique: Technique, test: AtomicTest) -> bool:
        current = platform.system().lower()
        return current in test.supported_platforms or "all" in test.supported_platforms

    def _execute_demo(self, technique: Technique, test: AtomicTest) -> ExecutionResult:
        duration = random.randint(50, 2500)
        base_id = technique.id.split(".")[0]
        output = DEMO_OUTPUTS.get(
            technique.id,
            DEMO_OUTPUTS.get(base_id, DEFAULT_DEMO_OUTPUT.format(duration=duration)),
        )
        detected = random.random() < 0.3
        detection_source = ""
        if detected:
            sources = [
                "Windows Defender",
                "Sysmon EventID 1",
                "Carbon Black Response",
                "CrowdStrike Falcon",
                "Sigma rule match",
            ]
            detection_source = random.choice(sources)

        return ExecutionResult(
            technique_id=technique.id,
            technique_name=technique.name,
            test_name=test.name,
            result=TechniqueResult.SUCCESS,
            output=output,
            duration_ms=duration,
            detected=detected,
            detection_source=detection_source,
        )

    def _execute_real(self, technique: Technique, test: AtomicTest) -> ExecutionResult:
        if test.elevation_required and not self._is_elevated():
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name=test.name,
                result=TechniqueResult.SKIPPED,
                error="Elevation required but process is not elevated",
            )

        if self._is_destructive(test) and not test.cleanup:
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name=test.name,
                result=TechniqueResult.SKIPPED,
                error="Destructive test skipped (no cleanup command defined)",
            )

        start = time.monotonic()
        try:
            proc = subprocess.run(
                test.command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self.command_timeout,
            )
            duration_ms = int((time.monotonic() - start) * 1000)
            if proc.returncode == 0:
                return ExecutionResult(
                    technique_id=technique.id,
                    technique_name=technique.name,
                    test_name=test.name,
                    result=TechniqueResult.SUCCESS,
                    output=proc.stdout,
                    duration_ms=duration_ms,
                )
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name=test.name,
                result=TechniqueResult.ERROR,
                output=proc.stdout,
                error=proc.stderr,
                duration_ms=duration_ms,
            )
        except subprocess.TimeoutExpired:
            duration_ms = int((time.monotonic() - start) * 1000)
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name=test.name,
                result=TechniqueResult.ERROR,
                error=f"Command timed out after {self.command_timeout}s",
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = int((time.monotonic() - start) * 1000)
            return ExecutionResult(
                technique_id=technique.id,
                technique_name=technique.name,
                test_name=test.name,
                result=TechniqueResult.ERROR,
                error=str(exc),
                duration_ms=duration_ms,
            )

    def _is_elevated(self) -> bool:
        if platform.system() == "Windows":
            try:
                import ctypes
                return bool(ctypes.windll.shell32.IsUserAnAdmin())
            except Exception:
                return False
        return os.geteuid() == 0

    def _is_destructive(self, test: AtomicTest) -> bool:
        destructive_patterns = [
            "del ", "rm ", "rmdir", "format ",
            "cipher /w", "wevtutil cl", "Clear-EventLog",
            "Remove-Item", "Stop-Service", "Disable-",
        ]
        cmd_lower = test.command.lower()
        return any(p.lower() in cmd_lower for p in destructive_patterns)
