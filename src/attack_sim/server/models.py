"""SQLite-backed storage for server state."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from attack_sim.common.models import (
    AgentInfo,
    AgentStatus,
    Campaign,
    CampaignStatus,
    ExecutionResult,
    TechniqueResult,
)


class ServerDB:
    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.init_db()

    def init_db(self) -> None:
        cur = self._conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS agents (
                agent_id TEXT PRIMARY KEY,
                hostname TEXT,
                ip_address TEXT,
                os_type TEXT,
                os_version TEXT,
                username TEXT,
                status TEXT,
                last_heartbeat TEXT,
                registered_at TEXT,
                tags TEXT
            );
            CREATE TABLE IF NOT EXISTS campaigns (
                campaign_id TEXT PRIMARY KEY,
                playbook_name TEXT,
                status TEXT,
                target_agents TEXT,
                started_at TEXT,
                completed_at TEXT,
                current_phase TEXT
            );
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT,
                technique_id TEXT,
                technique_name TEXT,
                test_name TEXT,
                agent_id TEXT,
                result TEXT,
                output TEXT,
                error TEXT,
                duration_ms INTEGER,
                timestamp TEXT,
                detected INTEGER,
                detection_source TEXT,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(campaign_id)
            );
        """)
        self._conn.commit()

    def save_agent(self, agent: AgentInfo) -> None:
        self._conn.execute(
            """INSERT OR REPLACE INTO agents
               (agent_id, hostname, ip_address, os_type, os_version,
                username, status, last_heartbeat, registered_at, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                agent.agent_id,
                agent.hostname,
                agent.ip_address,
                agent.os_type,
                agent.os_version,
                agent.username,
                agent.status.value,
                agent.last_heartbeat.isoformat(),
                agent.registered_at.isoformat(),
                json.dumps(agent.tags),
            ),
        )
        self._conn.commit()

    def get_agent(self, agent_id: str) -> AgentInfo | None:
        row = self._conn.execute(
            "SELECT * FROM agents WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        if row is None:
            return None
        return self._row_to_agent(row)

    def list_agents(self) -> list[AgentInfo]:
        rows = self._conn.execute("SELECT * FROM agents").fetchall()
        return [self._row_to_agent(r) for r in rows]

    def save_campaign(self, campaign: Campaign) -> None:
        self._conn.execute(
            """INSERT OR REPLACE INTO campaigns
               (campaign_id, playbook_name, status, target_agents,
                started_at, completed_at, current_phase)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                campaign.campaign_id,
                campaign.playbook_name,
                campaign.status.value,
                json.dumps(campaign.target_agents),
                campaign.started_at.isoformat() if campaign.started_at else None,
                campaign.completed_at.isoformat() if campaign.completed_at else None,
                campaign.current_phase,
            ),
        )
        self._conn.commit()

    def get_campaign(self, campaign_id: str) -> Campaign | None:
        row = self._conn.execute(
            "SELECT * FROM campaigns WHERE campaign_id = ?", (campaign_id,)
        ).fetchone()
        if row is None:
            return None
        campaign = self._row_to_campaign(row)
        campaign.results = self.get_results(campaign_id)
        return campaign

    def list_campaigns(self) -> list[Campaign]:
        rows = self._conn.execute("SELECT * FROM campaigns").fetchall()
        campaigns = []
        for r in rows:
            c = self._row_to_campaign(r)
            c.results = self.get_results(c.campaign_id)
            campaigns.append(c)
        return campaigns

    def save_result(self, campaign_id: str, result: ExecutionResult) -> None:
        self._conn.execute(
            """INSERT INTO results
               (campaign_id, technique_id, technique_name, test_name,
                agent_id, result, output, error, duration_ms,
                timestamp, detected, detection_source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                campaign_id,
                result.technique_id,
                result.technique_name,
                result.test_name,
                result.agent_id,
                result.result.value,
                result.output,
                result.error,
                result.duration_ms,
                result.timestamp.isoformat(),
                1 if result.detected else 0,
                result.detection_source,
            ),
        )
        self._conn.commit()

    def get_results(self, campaign_id: str) -> list[ExecutionResult]:
        rows = self._conn.execute(
            "SELECT * FROM results WHERE campaign_id = ? ORDER BY timestamp",
            (campaign_id,),
        ).fetchall()
        return [self._row_to_result(r) for r in rows]

    def _row_to_agent(self, row: sqlite3.Row) -> AgentInfo:
        agent = AgentInfo(
            agent_id=row["agent_id"],
            hostname=row["hostname"],
            ip_address=row["ip_address"],
            os_type=row["os_type"],
            os_version=row["os_version"],
            username=row["username"],
            tags=json.loads(row["tags"]) if row["tags"] else [],
        )
        agent.status = AgentStatus(row["status"])
        if row["last_heartbeat"]:
            agent.last_heartbeat = datetime.fromisoformat(row["last_heartbeat"])
        if row["registered_at"]:
            agent.registered_at = datetime.fromisoformat(row["registered_at"])
        return agent

    def _row_to_campaign(self, row: sqlite3.Row) -> Campaign:
        campaign = Campaign(
            campaign_id=row["campaign_id"],
            playbook_name=row["playbook_name"] or "",
            current_phase=row["current_phase"] or "",
            target_agents=json.loads(row["target_agents"]) if row["target_agents"] else [],
        )
        campaign.status = CampaignStatus(row["status"])
        if row["started_at"]:
            campaign.started_at = datetime.fromisoformat(row["started_at"])
        if row["completed_at"]:
            campaign.completed_at = datetime.fromisoformat(row["completed_at"])
        return campaign

    def _row_to_result(self, row: sqlite3.Row) -> ExecutionResult:
        r = ExecutionResult(
            technique_id=row["technique_id"],
            technique_name=row["technique_name"],
            test_name=row["test_name"],
            agent_id=row["agent_id"],
            output=row["output"] or "",
            error=row["error"] or "",
            duration_ms=row["duration_ms"] or 0,
            detected=bool(row["detected"]),
            detection_source=row["detection_source"] or "",
        )
        r.result = TechniqueResult(row["result"])
        if row["timestamp"]:
            r.timestamp = datetime.fromisoformat(row["timestamp"])
        return r

    def close(self) -> None:
        self._conn.close()
