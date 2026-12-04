"""System information collector for agent registration."""

from __future__ import annotations

import getpass
import logging
import platform
import socket
import uuid

from attack_sim.common.models import AgentInfo

logger = logging.getLogger(__name__)


class SystemCollector:
    def __init__(self, demo: bool = True) -> None:
        self.demo = demo

    def collect(self, demo: bool | None = None) -> AgentInfo:
        use_demo = demo if demo is not None else self.demo
        if use_demo:
            return self._collect_demo()
        return self._collect_real()

    def _collect_demo(self) -> AgentInfo:
        return AgentInfo(
            agent_id=str(uuid.uuid4())[:8],
            hostname="YOURHOST-WS01",
            ip_address="192.0.2.50",
            os_type="windows",
            os_version="Windows 10 Enterprise 10.0.19045",
            username="youruser",
        )

    def _collect_real(self) -> AgentInfo:
        hostname = socket.gethostname()
        try:
            ip_address = socket.gethostbyname(hostname)
        except socket.gaierror:
            ip_address = "127.0.0.1"

        os_type = platform.system().lower()
        os_version = f"{platform.system()} {platform.release()} {platform.version()}"

        try:
            username = getpass.getuser()
        except Exception:
            username = "unknown"

        return AgentInfo(
            agent_id=str(uuid.uuid4())[:8],
            hostname=hostname,
            ip_address=ip_address,
            os_type=os_type,
            os_version=os_version,
            username=username,
        )
