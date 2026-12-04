# Attack Simulation Framework

![Python](https://img.shields.io/badge/python-3.9%2B-blue?style=flat-square) ![License](https://img.shields.io/badge/license-MIT-green?style=flat-square) [![Docs](https://img.shields.io/badge/docs-mkdocs-blue?style=flat-square)](https://rumaiiis.github.io/attack-simulation-framework)

Runs controlled MITRE ATT&CK technique sequences against lab hosts and measures detection coverage. Playbooks define multi-phase attack chains; an agent executes atomic tests while a collector records what fired and what got caught.

Built for purple team exercises where you need a repeatable way to validate that your detections actually trigger.

## What it does

- **Technique library** -- 155 YAML definitions covering 13 ATT&CK tactical phases with atomic tests, Sigma rules, risk levels, and demo outputs
- **Playbooks** -- ordered phase sequences (recon, credential access, lateral movement, persistence) with configurable delays
- **Agent/server model** -- agent registers with the server, pulls assigned playbook, executes techniques, reports results
- **Detection scoring** -- tracks success/blocked/error per technique and whether the SIEM caught it
- **Demo mode** -- synthetic outputs for every technique so you can test the pipeline without touching real endpoints

## Technique Coverage (155 tests across 13 ATT&CK phases)

| Phase | Tactic | Tests | Key Techniques |
|---|---|---|---|
| 1 | Initial Access | 5 | T1566.001, T1566.002, T1091, T1204.002 |
| 2 | Execution | 16 | T1218.005, T1218.010, T1047, T1059.001/003/005 |
| 3 | Persistence | 16 | T1547.001, T1053.005, T1543.003, T1136.001 |
| 4 | Privilege Escalation | 20 | T1055.001/012, T1546.008, T1548.002, T1134 |
| 5 | Defense Evasion | 18 | T1140, T1112, T1562.001, T1070, T1564.004, T1036.005 |
| 6 | Credential Access | 15 | T1552.001/004, T1555, T1003.001/002/005 |
| 7 | Discovery | 18 | T1082, T1057, T1033, T1016, T1087, T1069, T1135 |
| 8 | Lateral Movement | 9 | T1021.001/002/006 |
| 9 | Collection | 6 | T1113, T1005, T1074.001, T1560.001, T1115 |
| 10 | Command and Control | 8 | T1105, T1071.001 |
| 11 | Exfiltration | 6 | T1030, T1041, T1048.003 |
| 12 | Impact | 10 | T1486, T1489, T1490 |
| 13 | Advanced Bypass | 8 | T1574.002, T1562.001, T1003.001, T1134.002 |

## Playbooks

- `comprehensive_attack_simulation.yml` -- Full 13-phase kill chain with 144 test cases across all ATT&CK tactics
- `full_attack_lifecycle.yml` -- End-to-end kill chain from initial access to impact
- `initial_foothold.yml` -- Discovery through persistence (recon, credential harvesting, establish persistence)
- `lateral_movement_chain.yml` -- Pivot across hosts using discovered credentials

## Project structure

```
techniques/              155 YAML technique definitions by tactic
  initial_access/        T1566.001, T1566.002, T1091, T1204.002
  execution/             T1218, T1047, T1059.001/003/005
  persistence/           T1547.001, T1053.005, T1543.003, T1136.001
  privilege_escalation/  T1055, T1546.008, T1548.002, T1134
  defense_evasion/       T1140, T1112, T1562.001, T1070, T1564, T1036
  credential_access/     T1552, T1555, T1003.001/002/005
  discovery/             T1082, T1057, T1033, T1016, T1087, T1069
  lateral_movement/      T1021.001/002/006
  collection/            T1113, T1005, T1074, T1560, T1115
  command_and_control/   T1105, T1071.001
  exfiltration/          T1030, T1041, T1048.003
  impact/                T1486, T1489, T1490
  advanced_bypass/       T1574.002, T1562.001, T1134.002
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


## Docker

```bash
docker build -t rumaiiis/attack-simulation-framework .
docker run --rm -p 8443:8443 rumaiiis/attack-simulation-framework
```

## Sample output

```text
$ attack-sim-server --demo --port 8443

[*] Attack Simulation Framework v1.0
[*] Loaded 155 techniques across 13 tactics
[*] Loaded 3 playbooks
[*] Demo mode: synthetic agents and execution
[*] Server listening on https://192.0.2.10:8443

[+] Agent registered: agent-ws01 (10.0.1.15, tags: workstation,dmz)
[+] Agent registered: agent-srv02 (10.0.1.20, tags: server,internal)

[*] Campaign started: initial_foothold (2 agents, 3 phases)

Phase 1: Reconnaissance
  T1087.001 Local Account Discovery    agent-ws01   [SUCCESS]  detected
  T1082    System Info Discovery        agent-ws01   [SUCCESS]  detected
  T1018    Remote System Discovery      agent-ws01   [SUCCESS]  missed

Phase 2: Credential Access
  T1003.001 LSASS Memory Dump          agent-ws01   [BLOCKED]  detected
  T1558.003 Kerberoasting              agent-srv02  [SUCCESS]  missed

Phase 3: Persistence
  T1547.001 Registry Run Keys          agent-ws01   [SUCCESS]  detected
  T1053.005 Scheduled Task             agent-srv02  [SUCCESS]  detected

Campaign complete: 7 techniques | 5 success, 1 blocked, 0 error
Detection coverage: 71.4% (5/7 detected)
Detection gaps: T1018, T1558.003
HTML report saved to output/campaign_report.html
```

## Safety

All demo outputs use synthetic data -- RFC 5737 addresses (198.51.100.x), .test domains, and fictional hostnames. Real execution mode runs actual commands and should only be used in isolated lab environments with explicit authorization.

## Tests

```bash
make test
```

## See also

- [detection-as-code](https://github.com/rumaiiis/detection-as-code) -- CI/CD pipeline for Sigma rule testing and SIEM conversion
- [attack-path-mapper](https://github.com/rumaiiis/attack-path-mapper) -- identity attack path analysis with risk scoring
- [sentinel-coverage-dashboard](https://github.com/rumaiiis/sentinel-coverage-dashboard) -- ATT&CK coverage mapping and gap analysis
- [security-toolkit-demo](https://github.com/rumaiiis/security-toolkit-demo) -- integration demos chaining tools into IR pipelines

## Author

**Rumais PP** -- Detection Engineer -- [rumaiiis.github.io](https://rumaiiis.github.io) -- [LinkedIn](https://www.linkedin.com/in/rumais-pp)

## License

MIT
