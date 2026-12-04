# Attack Simulation Framework

Runs controlled MITRE ATT&CK technique sequences against lab hosts and measures detection coverage. Playbooks define multi-phase attack chains; an agent executes atomic tests while a collector records what fired and what got caught.

Built for purple team exercises where you need a repeatable way to validate that your detections actually trigger.

## What it does

- **Technique library** -- YAML definitions for each ATT&CK technique with atomic tests, expected log sources, and inline Sigma rules
- **Playbooks** -- ordered phase sequences (recon, credential access, lateral movement, persistence) with configurable delays
- **Agent/server model** -- agent registers with the server, pulls assigned playbook, executes techniques, reports results
- **Detection scoring** -- tracks success/blocked/error per technique and whether the SIEM caught it
- **Demo mode** -- synthetic outputs for every technique so you can test the pipeline without touching real endpoints

## Techniques included

| Tactic | Technique | ID |
|---|---|---|
| Discovery | Local Account Discovery | T1087.001 |
| Discovery | System Info Discovery | T1082 |
| Discovery | Remote System Discovery | T1018 |
| Execution | PowerShell | T1059.001 |
| Execution | Windows Command Shell | T1059.003 |
| Credential Access | LSASS Memory Dump | T1003.001 |
| Credential Access | Kerberoasting | T1558.003 |
| Lateral Movement | SMB Admin Shares | T1021.002 |
| Persistence | Registry Run Keys | T1547.001 |
| Persistence | Scheduled Task | T1053.005 |
| Defense Evasion | File Deletion | T1070.004 |
| Defense Evasion | Disable Security Tools | T1562.001 |

## Playbooks

- `initial_foothold.yml` -- Discovery through persistence (recon, credential harvesting, establish persistence)
- `lateral_movement_chain.yml` -- Pivot across hosts using discovered credentials
- `full_attack_lifecycle.yml` -- End-to-end kill chain from initial access to impact

## Project structure

```
techniques/              YAML technique definitions by tactic
  discovery/             T1087.001, T1082, T1018
  credential_access/     T1003.001, T1558.003
  execution/             T1059.001, T1059.003
  lateral_movement/      T1021.002
  persistence/           T1547.001, T1053.005
  defense_evasion/       T1070.004, T1562.001
playbooks/               Attack chain playbook definitions
src/attack_sim/
  common/
    models.py            Data models (Agent, Campaign, Technique, ExecutionResult)
    attack_mapping.py    MITRE ATT&CK tactic/technique mappings
  server/
    app.py               Flask app factory + CLI entry point
    api.py               REST API endpoints (Flask blueprint)
    agent_manager.py     Agent registration and heartbeat tracking
    campaign.py          Campaign orchestration engine
    technique_library.py YAML technique loader and filter
    results.py           Detection gap analysis and scoring
    reporter.py          HTML report generator with inline SVG charts
    models.py            SQLite persistence layer
  agent/
    agent.py             Main agent loop + CLI entry point
    executor.py          Runs atomic tests (real or demo mode)
    collector.py         Gathers host info for registration
    cleanup.py           Reverses technique side effects (LIFO)
    transport.py         HTTP client for server communication
tests/                   85 pytest tests across 10 files
```

## Setup

```bash
pip install -r requirements.txt

# or install as editable package
pip install -e .
```

## Usage

The framework runs as two components: a C2 server that orchestrates campaigns, and agents deployed to target hosts.

```bash
# Start the server in demo mode (synthetic agents + completed campaign)
attack-sim-server --demo --port 8443

# Start an agent in demo mode (synthetic execution, no real commands)
attack-sim-agent --server https://192.0.2.10:8443 --demo --tags web,dmz

# Start the server with a custom techniques directory
attack-sim-server --techniques-dir ./techniques --db-path ./data/server.db

# Run an agent in live mode against a lab target (real command execution)
attack-sim-agent --server https://198.51.100.10:8443 --live --interval 15
```

The REST API exposes campaign management at `http://<host>:8443/api/`:

```bash
# List registered agents
curl http://192.0.2.10:8443/api/agents

# Create and start a campaign
curl -X POST http://192.0.2.10:8443/api/campaigns \
  -H 'Content-Type: application/json' \
  -d '{"playbook": "initial_foothold", "agents": ["agent-01"]}'

# Get HTML report with SVG charts
curl http://192.0.2.10:8443/api/campaigns/<id>/report?format=html -o report.html
```

## Safety

All demo outputs use synthetic data -- RFC 5737 addresses (198.51.100.x), .test domains, and fictional hostnames. Real execution mode runs actual commands and should only be used in isolated lab environments with explicit authorization.

## Tests

```bash
make test
```

## License

MIT
