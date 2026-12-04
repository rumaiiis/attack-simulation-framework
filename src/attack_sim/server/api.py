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
from attack_sim.server.compare import ReportComparator
from attack_sim.server.success_tracker import SuccessTracker
from attack_sim.server.agent_groups import GroupManager
from attack_sim.server.scheduler import (
    CampaignScheduler,
    ScheduleFrequency,
)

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


@api_bp.route("/api/campaigns/compare", methods=["GET"])
def compare_campaigns() -> Any:
    baseline_id = request.args.get("baseline")
    current_id = request.args.get("current")
    if not baseline_id or not current_id:
        return jsonify({"error": "baseline and current query params required"}), 400

    engine = _get_campaign_engine()
    baseline = engine.get_status(baseline_id)
    current = engine.get_status(current_id)
    if baseline is None or current is None:
        return jsonify({"error": "Campaign not found"}), 404

    comparator = ReportComparator()
    comparison = comparator.compare(baseline, current)

    fmt = request.args.get("format", "json")
    if fmt == "html":
        with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as tmp:
            comparator.generate_comparison_html(comparison, tmp.name)
            return send_file(tmp.name, mimetype="text/html")

    return jsonify(comparison), 200


@api_bp.route("/api/stats/techniques", methods=["GET"])
def technique_success_rates() -> tuple[Any, int]:
    engine = _get_campaign_engine()
    tracker = SuccessTracker()
    for cid in engine._campaigns:
        c = engine.get_status(cid)
        if c:
            tracker.add_campaign(c)

    stats = tracker.technique_stats()
    output = {}
    for tid, s in stats.items():
        output[tid] = {
            "technique_name": s.technique_name,
            "total_runs": s.total_runs,
            "success_rate": round(s.success_rate, 1),
            "block_rate": round(s.block_rate, 1),
            "detection_rate": round(s.detection_rate, 1),
            "campaigns": s.campaigns,
        }
    return jsonify(output), 200


@api_bp.route("/api/stats/trend", methods=["GET"])
def campaign_trend() -> tuple[Any, int]:
    engine = _get_campaign_engine()
    tracker = SuccessTracker()
    for cid in engine._campaigns:
        c = engine.get_status(cid)
        if c:
            tracker.add_campaign(c)
    return jsonify(tracker.trend_data()), 200


@api_bp.route("/api/stats/least-detected", methods=["GET"])
def least_detected() -> tuple[Any, int]:
    engine = _get_campaign_engine()
    tracker = SuccessTracker()
    for cid in engine._campaigns:
        c = engine.get_status(cid)
        if c:
            tracker.add_campaign(c)

    top_n = int(request.args.get("n", 10))
    stats = tracker.least_detected(top_n)
    output = [{
        "technique_id": s.technique_id,
        "technique_name": s.technique_name,
        "detection_rate": round(s.detection_rate, 1),
        "total_runs": s.total_runs,
    } for s in stats]
    return jsonify(output), 200


def _get_scheduler() -> CampaignScheduler:
    if "SCHEDULER" not in current_app.config:
        current_app.config["SCHEDULER"] = CampaignScheduler()
    return current_app.config["SCHEDULER"]


@api_bp.route("/api/schedules", methods=["POST"])
def create_schedule() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    freq = ScheduleFrequency(data.get("frequency", "once"))
    schedule = _get_scheduler().create_schedule(
        playbook_name=data.get("playbook_name", ""),
        target_agents=data.get("target_agents"),
        agent_tags=data.get("agent_tags"),
        frequency=freq,
        max_runs=data.get("max_runs"),
        description=data.get("description", ""),
    )
    return jsonify(schedule.to_dict()), 201


@api_bp.route("/api/schedules", methods=["GET"])
def list_schedules() -> tuple[Any, int]:
    active_only = request.args.get("active", "false").lower() == "true"
    schedules = _get_scheduler().list_schedules(active_only=active_only)
    return jsonify([s.to_dict() for s in schedules]), 200


@api_bp.route("/api/schedules/<schedule_id>", methods=["GET"])
def get_schedule(schedule_id: str) -> tuple[Any, int]:
    schedule = _get_scheduler().get_schedule(schedule_id)
    if schedule is None:
        return jsonify({"error": "Schedule not found"}), 404
    return jsonify(schedule.to_dict()), 200


@api_bp.route("/api/schedules/<schedule_id>/pause", methods=["POST"])
def pause_schedule(schedule_id: str) -> tuple[Any, int]:
    ok = _get_scheduler().pause_schedule(schedule_id)
    if not ok:
        return jsonify({"error": "Cannot pause schedule"}), 400
    schedule = _get_scheduler().get_schedule(schedule_id)
    return jsonify(schedule.to_dict()), 200


@api_bp.route("/api/schedules/<schedule_id>/resume", methods=["POST"])
def resume_schedule(schedule_id: str) -> tuple[Any, int]:
    ok = _get_scheduler().resume_schedule(schedule_id)
    if not ok:
        return jsonify({"error": "Cannot resume schedule"}), 400
    schedule = _get_scheduler().get_schedule(schedule_id)
    return jsonify(schedule.to_dict()), 200


@api_bp.route("/api/schedules/<schedule_id>", methods=["DELETE"])
def delete_schedule(schedule_id: str) -> tuple[Any, int]:
    ok = _get_scheduler().delete_schedule(schedule_id)
    if not ok:
        return jsonify({"error": "Schedule not found"}), 404
    return jsonify({"status": "deleted"}), 200


def _get_group_manager() -> GroupManager:
    if "GROUP_MANAGER" not in current_app.config:
        current_app.config["GROUP_MANAGER"] = GroupManager()
    return current_app.config["GROUP_MANAGER"]


@api_bp.route("/api/groups", methods=["GET"])
def list_groups() -> tuple[Any, int]:
    gm = _get_group_manager()
    return jsonify([g.to_dict() for g in gm.list_groups()]), 200


@api_bp.route("/api/groups", methods=["POST"])
def create_group() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    gm = _get_group_manager()
    group = gm.create_group(
        name=data.get("name", ""),
        tags=data.get("tags", []),
        technique_filter=data.get("technique_filter"),
        description=data.get("description", ""),
    )
    return jsonify(group.to_dict()), 201


@api_bp.route("/api/groups/<group_name>/agents", methods=["GET"])
def group_agents(group_name: str) -> tuple[Any, int]:
    gm = _get_group_manager()
    agents = gm.resolve_agents(
        group_name, _get_agent_manager().list_active_agents()
    )
    return jsonify([a.to_dict() for a in agents]), 200


@api_bp.route("/api/groups/plan", methods=["POST"])
def targeting_plan() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    groups = data.get("groups", [])
    lib = _get_technique_lib()
    all_tech_ids = [t.technique_id for t in lib.list_techniques()]
    all_agents = _get_agent_manager().list_active_agents()
    gm = _get_group_manager()
    plan = gm.build_targeting_plan(groups, all_agents, all_tech_ids)
    return jsonify(plan), 200
