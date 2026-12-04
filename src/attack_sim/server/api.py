"""Flask REST API blueprint for the attack simulation server."""

from __future__ import annotations

import tempfile
from typing import Any

from flask import Blueprint, current_app, jsonify, request, send_file

from attack_sim.common.models import (
    AgentInfo,
    Campaign,
    CampaignStatus,
    ExecutionResult,
    Playbook,
    PlaybookPhase,
)
from attack_sim.server.results import ResultsAnalyzer
from attack_sim.server.reporter import ReportGenerator

api_bp = Blueprint("api", __name__)


def _get_agent_manager() -> Any:
    return current_app.config["AGENT_MANAGER"]


def _get_campaign_engine() -> Any:
    return current_app.config["CAMPAIGN_ENGINE"]


def _get_technique_lib() -> Any:
    return current_app.config["TECHNIQUE_LIBRARY"]


@api_bp.route("/api/agents/register", methods=["POST"])
def register_agent() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    info = AgentInfo.from_dict(data)
    agent_id = _get_agent_manager().register_agent(info)
    return jsonify({"agent_id": agent_id, "status": "registered"}), 201


@api_bp.route("/api/agents/<agent_id>/heartbeat", methods=["POST"])
def agent_heartbeat(agent_id: str) -> tuple[Any, int]:
    ok = _get_agent_manager().heartbeat(agent_id)
    if not ok:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify({"status": "ok"}), 200


@api_bp.route("/api/agents", methods=["GET"])
def list_agents() -> tuple[Any, int]:
    agents = _get_agent_manager().list_active_agents()
    return jsonify([a.to_dict() for a in agents]), 200


@api_bp.route("/api/agents/<agent_id>", methods=["GET"])
def get_agent(agent_id: str) -> tuple[Any, int]:
    agent = _get_agent_manager().get_agent(agent_id)
    if agent is None:
        return jsonify({"error": "Agent not found"}), 404
    return jsonify(agent.to_dict()), 200


@api_bp.route("/api/techniques", methods=["GET"])
def list_techniques() -> tuple[Any, int]:
    lib = _get_technique_lib()
    tactic = request.args.get("tactic")
    platform = request.args.get("platform")
    if tactic:
        techniques = lib.filter_by_tactic(tactic)
    elif platform:
        techniques = lib.filter_by_platform(platform)
    else:
        techniques = lib.list_techniques()
    return jsonify([t.to_dict() for t in techniques]), 200


@api_bp.route("/api/techniques/<technique_id>", methods=["GET"])
def get_technique(technique_id: str) -> tuple[Any, int]:
    technique = _get_technique_lib().get_technique(technique_id)
    if technique is None:
        return jsonify({"error": "Technique not found"}), 404
    return jsonify(technique.to_dict()), 200


@api_bp.route("/api/campaigns", methods=["POST"])
def create_campaign() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    playbook_data = data.get("playbook", {})
    phases = []
    for p in playbook_data.get("phases", []):
        phases.append(PlaybookPhase(
            name=p.get("name", ""),
            techniques=p.get("techniques", []),
            delay_seconds=p.get("delay_seconds", 5),
        ))
    playbook = Playbook(
        name=playbook_data.get("name", ""),
        description=playbook_data.get("description", ""),
        author=playbook_data.get("author", ""),
        version=playbook_data.get("version", "1.0"),
        phases=phases,
    )
    target_agents = data.get("target_agents", [])
    campaign = _get_campaign_engine().create_campaign(playbook, target_agents)
    return jsonify(campaign.to_dict()), 201


@api_bp.route("/api/campaigns", methods=["GET"])
def list_campaigns() -> tuple[Any, int]:
    engine = _get_campaign_engine()
    campaigns = []
    for cid in engine._campaigns:
        c = engine.get_status(cid)
        if c:
            campaigns.append(c.to_dict())
    return jsonify(campaigns), 200


@api_bp.route("/api/campaigns/<campaign_id>", methods=["GET"])
def get_campaign(campaign_id: str) -> tuple[Any, int]:
    campaign = _get_campaign_engine().get_status(campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404
    return jsonify(campaign.to_dict()), 200


@api_bp.route("/api/campaigns/<campaign_id>/start", methods=["POST"])
def start_campaign(campaign_id: str) -> tuple[Any, int]:
    ok = _get_campaign_engine().start_campaign(campaign_id)
    if not ok:
        return jsonify({"error": "Cannot start campaign"}), 400
    campaign = _get_campaign_engine().get_status(campaign_id)
    return jsonify(campaign.to_dict()), 200


@api_bp.route("/api/campaigns/<campaign_id>/abort", methods=["POST"])
def abort_campaign(campaign_id: str) -> tuple[Any, int]:
    ok = _get_campaign_engine().abort_campaign(campaign_id)
    if not ok:
        return jsonify({"error": "Cannot abort campaign"}), 400
    campaign = _get_campaign_engine().get_status(campaign_id)
    return jsonify(campaign.to_dict()), 200


@api_bp.route("/api/campaigns/<campaign_id>/results", methods=["POST"])
def post_result(campaign_id: str) -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    result = ExecutionResult.from_dict(data)
    ok = _get_campaign_engine().record_result(campaign_id, result)
    if not ok:
        return jsonify({"error": "Campaign not found"}), 404
    return jsonify({"status": "recorded"}), 201


@api_bp.route("/api/campaigns/<campaign_id>/report", methods=["GET"])
def campaign_report(campaign_id: str) -> Any:
    campaign = _get_campaign_engine().get_status(campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404

    analyzer = ResultsAnalyzer()
    report_data = analyzer.generate_report_data(campaign)

    fmt = request.args.get("format", "json")
    if fmt == "html":
        generator = ReportGenerator()
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as tmp:
            generator.generate(campaign, report_data, tmp.name)
            return send_file(tmp.name, mimetype="text/html")

    return jsonify(report_data), 200
