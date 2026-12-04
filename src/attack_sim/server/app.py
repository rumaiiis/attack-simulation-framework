"""Flask application factory and CLI entry point for the attack simulation server."""

from __future__ import annotations

import argparse
import os
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from flask import Flask

from attack_sim.common.models import (
    AgentInfo,
    AgentStatus,
    ExecutionResult,
    Playbook,
    PlaybookPhase,
    TechniqueResult,
)
from attack_sim.server.agent_manager import AgentManager
from attack_sim.server.api import api_bp
from attack_sim.server.campaign import CampaignEngine
from attack_sim.server.models import ServerDB
from attack_sim.server.technique_library import TechniqueLibrary


def create_app(config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("ATTACK_SIM_SECRET", "dev-only-key")

    if config:
        app.config.update(config)

    db_path = app.config.get("DB_PATH", ":memory:")
    db = ServerDB(db_path)

    technique_lib = TechniqueLibrary()
    techniques_dir = app.config.get("TECHNIQUES_DIR")
    if techniques_dir:
        technique_lib.load_techniques(techniques_dir)

    agent_manager = AgentManager(db)
    campaign_engine = CampaignEngine(db, technique_lib, agent_manager)

    app.config["SERVER_DB"] = db
    app.config["TECHNIQUE_LIBRARY"] = technique_lib
    app.config["AGENT_MANAGER"] = agent_manager
    app.config["CAMPAIGN_ENGINE"] = campaign_engine

    app.register_blueprint(api_bp)

    if app.config.get("DEMO_MODE"):
        with app.app_context():
            _populate_demo_data(agent_manager, campaign_engine)

    return app


def _populate_demo_data(
    agent_manager: AgentManager,
    campaign_engine: CampaignEngine,
) -> None:
    now = datetime.now(timezone.utc)

    agents = [
        AgentInfo(
            agent_id="agent-ws01",
            hostname="YOURHOST-WS01",
            ip_address="192.0.2.50",
            os_type="windows",
            os_version="10.0.19045",
            username="analyst",
            status=AgentStatus.ACTIVE,
            last_heartbeat=now,
            registered_at=now - timedelta(hours=2),
            tags=["workstation", "demo"],
        ),
        AgentInfo(
            agent_id="agent-dc01",
            hostname="YOURHOST-DC01",
            ip_address="192.0.2.51",
            os_type="windows",
            os_version="10.0.20348",
            username="SYSTEM",
            status=AgentStatus.ACTIVE,
            last_heartbeat=now,
            registered_at=now - timedelta(hours=2),
            tags=["domain-controller", "demo"],
        ),
    ]

    for agent in agents:
        agent_manager.register_agent(agent)
        agent_manager.heartbeat(agent.agent_id)

    playbook = Playbook(
        name="Demo Adversary Playbook",
        description="Synthetic campaign for demonstration purposes",
        author="attack-sim-demo",
        version="1.0",
        phases=[
            PlaybookPhase(
                name="Discovery",
                techniques=["T1087.001", "T1082", "T1018"],
                delay_seconds=5,
            ),
            PlaybookPhase(
                name="Credential Access",
                techniques=["T1003.001", "T1558.003"],
                delay_seconds=10,
            ),
            PlaybookPhase(
                name="Lateral Movement",
                techniques=["T1021.002"],
                delay_seconds=5,
            ),
            PlaybookPhase(
                name="Defense Evasion",
                techniques=["T1070.001", "T1562.001"],
                delay_seconds=5,
            ),
        ],
    )

    target_ids = [a.agent_id for a in agents]
    campaign = campaign_engine.create_campaign(playbook, target_ids)
    campaign_engine.start_campaign(campaign.campaign_id)

    technique_names = {
        "T1087.001": "Account Discovery - Local Account",
        "T1082": "System Information Discovery",
        "T1018": "Remote System Discovery",
        "T1003.001": "LSASS Memory Credential Dumping",
        "T1558.003": "Kerberoasting",
        "T1021.002": "SMB/Windows Admin Shares",
        "T1070.001": "Clear Windows Event Logs",
        "T1562.001": "Disable or Modify Tools",
    }

    phase_names = ["Discovery", "Credential Access", "Lateral Movement", "Defense Evasion"]
    all_techniques = [
        ["T1087.001", "T1082", "T1018"],
        ["T1003.001", "T1558.003"],
        ["T1021.002"],
        ["T1070.001", "T1562.001"],
    ]

    random.seed(42)
    base_time = campaign.started_at or now
    offset = 0

    for phase_idx, (phase_name, techniques) in enumerate(zip(phase_names, all_techniques)):
        campaign.current_phase = phase_name
        for tech_id in techniques:
            for agent in agents:
                offset += random.randint(2, 8)
                ts = base_time + timedelta(seconds=offset)

                roll = random.random()
                if roll < 0.55:
                    result = TechniqueResult.SUCCESS
                elif roll < 0.80:
                    result = TechniqueResult.BLOCKED
                else:
                    result = TechniqueResult.ERROR

                detected = result == TechniqueResult.BLOCKED or random.random() < 0.4
                det_source = ""
                if detected:
                    sources = [
                        "Sysmon EventID 1",
                        "Windows Security 4688",
                        "EDR behavioral alert",
                        "Sigma rule match",
                        "Network IDS signature",
                    ]
                    det_source = random.choice(sources)

                exec_result = ExecutionResult(
                    technique_id=tech_id,
                    technique_name=technique_names.get(tech_id, tech_id),
                    test_name=f"atomic-{tech_id.lower().replace('.', '-')}",
                    agent_id=agent.agent_id,
                    result=result,
                    output=f"Simulated output for {tech_id}" if result == TechniqueResult.SUCCESS else "",
                    error=f"Simulated error for {tech_id}" if result == TechniqueResult.ERROR else "",
                    duration_ms=random.randint(50, 3000),
                    timestamp=ts,
                    detected=detected,
                    detection_source=det_source,
                )
                campaign_engine.record_result(campaign.campaign_id, exec_result)

    campaign_engine.complete_campaign(campaign.campaign_id)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="attack-sim-server",
        description="Attack Simulation Framework -- C2 Server",
    )
    sub = parser.add_subparsers(dest="command")

    # Default: run server
    run_p = sub.add_parser("serve", help="Start the C2 server")
    run_p.add_argument("--host", default="0.0.0.0", help="Bind address")
    run_p.add_argument("--port", type=int, default=8443, help="Listen port")
    run_p.add_argument("--demo", action="store_true", help="Populate synthetic demo data on startup")
    run_p.add_argument("--db-path", default="./data/server.db", help="SQLite database path")
    run_p.add_argument("--techniques-dir", default="./techniques", help="YAML techniques directory")

    # Demo report
    demo_p = sub.add_parser("demo-report", help="Generate a demo exercise report with 144 synthetic test cases")
    demo_p.add_argument("--output", "-o", default="demo_exercise_report.html", help="Output HTML file path")
    demo_p.add_argument("--client", default="Demo Organization", help="Client name for the report")
    demo_p.add_argument("--date", default="December 2026", help="Report date string")

    # Backward compat: top-level flags for serve
    parser.add_argument("--host", default="0.0.0.0", help="Bind address")
    parser.add_argument("--port", type=int, default=8443, help="Listen port")
    parser.add_argument("--demo", action="store_true", help="Populate synthetic demo data on startup")
    parser.add_argument("--db-path", default="./data/server.db", help="SQLite database path")
    parser.add_argument("--techniques-dir", default="./techniques", help="YAML techniques directory")

    args = parser.parse_args()

    if args.command == "demo-report":
        from attack_sim.server.exercise_report import generate_demo_report

        path = generate_demo_report(
            client_name=args.client,
            report_date=args.date,
            output_path=args.output,
        )
        print(f"Exercise report generated: {path}")
        return

    config: dict[str, Any] = {
        "DB_PATH": args.db_path,
        "TECHNIQUES_DIR": args.techniques_dir,
        "DEMO_MODE": args.demo,
    }

    app = create_app(config)
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
