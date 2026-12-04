"""HTTP transport layer for agent-to-server communication."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from attack_sim.common.models import AgentInfo, ExecutionResult

logger = logging.getLogger(__name__)

DEFAULT_SERVER_URL = "https://192.0.2.10:8443"
DEFAULT_TIMEOUT = 30
MAX_RETRIES = 3
BACKOFF_FACTOR = 1.0


class ServerTransport:
    def __init__(
        self,
        server_url: str | None = None,
        api_key: str | None = None,
        verify_ssl: bool = True,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        self.server_url = (
            server_url
            or os.environ.get("ATTACK_SIM_SERVER_URL", DEFAULT_SERVER_URL)
        ).rstrip("/")
        self.api_key = api_key or os.environ.get("ATTACK_SIM_API_KEY", "")
        self.verify_ssl = verify_ssl
        self.timeout = timeout
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=MAX_RETRIES,
            backoff_factor=BACKOFF_FACTOR,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PUT"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        if self.api_key:
            session.headers["Authorization"] = f"Bearer {self.api_key}"
        session.headers["Content-Type"] = "application/json"
        return session

    def _url(self, path: str) -> str:
        return f"{self.server_url}/api/v1{path}"

    def _request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("verify", self.verify_ssl)
        resp = self.session.request(method, self._url(path), **kwargs)
        resp.raise_for_status()
        return resp

    def register(self, agent_info: AgentInfo) -> str:
        resp = self._request("POST", "/agents/register", json=agent_info.to_dict())
        data = resp.json()
        return data.get("agent_id", agent_info.agent_id)

    def heartbeat(self, agent_id: str) -> bool:
        try:
            self._request("POST", f"/agents/{agent_id}/heartbeat")
            return True
        except requests.RequestException as exc:
            logger.warning("Heartbeat failed for %s: %s", agent_id, exc)
            return False

    def fetch_technique(self, technique_id: str) -> dict[str, Any] | None:
        try:
            resp = self._request("GET", f"/techniques/{technique_id}")
            return resp.json()
        except requests.RequestException as exc:
            logger.warning("Failed to fetch technique %s: %s", technique_id, exc)
            return None

    def submit_result(self, campaign_id: str, result: ExecutionResult) -> bool:
        try:
            self._request(
                "POST",
                f"/campaigns/{campaign_id}/results",
                json=result.to_dict(),
            )
            return True
        except requests.RequestException as exc:
            logger.warning("Failed to submit result: %s", exc)
            return False

    def poll_assignments(self, agent_id: str) -> list[dict[str, Any]]:
        try:
            resp = self._request("GET", f"/agents/{agent_id}/assignments")
            data = resp.json()
            return data.get("assignments", [])
        except requests.RequestException as exc:
            logger.debug("No assignments for %s: %s", agent_id, exc)
            return []
