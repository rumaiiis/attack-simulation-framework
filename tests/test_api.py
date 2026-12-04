"""Tests for attack_sim.server.api (Flask routes)."""

import pytest

from attack_sim.server.app import create_app


@pytest.fixture()
def client(tmp_path):
    config = {
        "DB_PATH": str(tmp_path / "test.db"),
        "TESTING": True,
    }
    app = create_app(config)
    with app.test_client() as c:
        yield c


def _register_agent(client, hostname="YOURHOST-WS01", ip="198.51.100.10"):
    return client.post(
        "/api/agents/register",
        json={
            "hostname": hostname,
            "ip_address": ip,
            "os_type": "windows",
            "os_version": "10.0.19045",
            "username": "testuser",
        },
    )


class TestAgentRoutes:
    def test_register_agent(self, client):
        resp = _register_agent(client)
        assert resp.status_code == 201
        data = resp.get_json()
        assert "agent_id" in data

    def test_list_agents(self, client):
        _register_agent(client, "YOURHOST-WS01", "198.51.100.10")
        _register_agent(client, "YOURHOST-WS02", "198.51.100.20")
        resp = client.get("/api/agents")
        assert resp.status_code == 200
        agents = resp.get_json()
        assert isinstance(agents, list)

    def test_get_agent(self, client):
        reg = _register_agent(client)
        agent_id = reg.get_json()["agent_id"]
        resp = client.get(f"/api/agents/{agent_id}")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["hostname"] == "YOURHOST-WS01"

    def test_get_agent_not_found(self, client):
        resp = client.get("/api/agents/nonexistent")
        assert resp.status_code == 404


class TestCampaignRoutes:
    def test_create_campaign(self, client):
        resp = client.post(
            "/api/campaigns",
            json={
                "playbook": {
                    "name": "test_playbook",
                    "phases": [
                        {"name": "recon", "techniques": ["T1087.001"]},
                    ],
                },
                "target_agents": ["agt-01"],
            },
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert "campaign_id" in data

    def test_list_campaigns(self, client):
        client.post(
            "/api/campaigns",
            json={
                "playbook": {"name": "recon_playbook", "phases": []},
                "target_agents": ["agt-01"],
            },
        )
        resp = client.get("/api/campaigns")
        assert resp.status_code == 200
        campaigns = resp.get_json()
        assert isinstance(campaigns, list)


class TestResultRoutes:
    def test_submit_result(self, client):
        campaign = client.post(
            "/api/campaigns",
            json={
                "playbook": {"name": "test_pb", "phases": []},
                "target_agents": ["agt-01"],
            },
        )
        cid = campaign.get_json()["campaign_id"]
        client.post(f"/api/campaigns/{cid}/start")
        resp = client.post(
            f"/api/campaigns/{cid}/results",
            json={
                "technique_id": "T1087.001",
                "agent_id": "agt-01",
                "result": "success",
                "output": "Administrator\nGuest",
                "duration_ms": 142,
                "detected": True,
            },
        )
        assert resp.status_code == 201


class TestTechniqueRoutes:
    def test_get_techniques(self, client):
        resp = client.get("/api/techniques")
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)
