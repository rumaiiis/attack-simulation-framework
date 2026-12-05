# Attack Simulation Framework

[![CI](https://github.com/rumaiiis/attack-simulation-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/rumaiiis/attack-simulation-framework/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
[![Docs](https://img.shields.io/badge/docs-mkdocs-blue?style=flat-square)](https://rumaiiis.github.io/attack-simulation-framework)
[![Docker](https://img.shields.io/badge/docker-ready-blue?style=flat-square)](https://hub.docker.com/r/rumaiiis/attack-simulation-framework)
[![CodeQL](https://github.com/rumaiiis/attack-simulation-framework/actions/workflows/codeql.yml/badge.svg)](https://github.com/rumaiiis/attack-simulation-framework/actions/workflows/codeql.yml)

Open-source adversary simulation platform for purple team exercises. Run controlled MITRE ATT&CK technique sequences against lab endpoints, measure detection coverage across EDR and SIEM layers, and generate professional exercise reports -- all from a single framework.

<p align="center">
  <img src="assets/demo.svg" alt="Demo" width="800" />
</p>

## Why this exists

Purple team exercises need a repeatable, structured way to execute ATT&CK techniques, track what got blocked vs. detected vs. missed, and produce reports that stakeholders can act on. This framework handles the full workflow: define an attack chain in a playbook, deploy agents to lab hosts, execute techniques, collect detection outcomes, and generate a report with scorecards, charts, and per-technique operator logs.

## Key features

- **191 technique definitions** across 13 ATT&CK tactical phases (155 Windows + 36 Linux), each with atomic test commands, expected outputs, risk ratings, and mapped Sigma rules
- **Campaign playbooks** -- ordered multi-phase attack chains with configurable inter-phase delays
- **Agent/server architecture** -- lightweight Python agents register with a Flask C2 server, pull assigned playbooks, execute techniques, and report results
- **Dual detection scoring** -- tracks outcomes for both EDR (Blocked / Alerted / Not Detected) and SIEM layers independently
- **Professional exercise reports** -- HTML reports with cover page, executive summary, ATT&CK scorecard, inline SVG charts (pie, stacked bar, heatmap, progress bars), per-technique operator log, and appendix
- **Demo mode** -- synthetic execution outputs for every technique so you can test the full pipeline without touching real endpoints
- **REST API** -- campaign management, agent registration, technique browsing, and report generation over HTTP
- **Docker support** -- single container deployment for server or agent

## Technique coverage

191 test cases across 13 ATT&CK phases covering the full kill chain:

### Windows (155 techniques)

| Phase | ATT&CK Tactic | Tests | Key Techniques |
|-------|---------------|-------|----------------|
| 1 | Initial Access | 5 | T1566.001 Phishing Attachment, T1566.002 Spearphishing Link, T1091 Removable Media, T1204.002 Malicious File |
| 2 | Execution | 16 | T1218.005 Mshta, T1218.010 Regsvr32, T1047 WMI, T1059.001/.003/.005 PowerShell/CMD/VBS |
| 3 | Persistence | 16 | T1547.001 Registry Run Keys, T1053.005 Scheduled Tasks, T1543.003 Windows Services, T1136.001 Local Accounts |
| 4 | Privilege Escalation | 20 | T1055.001/.004/.012/.013 Process Injection variants, T1546.008 Accessibility Features, T1548.002 UAC Bypass (7 methods), T1134 Token Manipulation |
| 5 | Defense Evasion | 18 | T1140 Deobfuscation, T1112 Registry Modification, T1562.001 Disable Security Tools, T1070 Indicator Removal, T1564.004 ADS, T1036 Masquerading, T1027 Obfuscation, T1197 BITS |
| 6 | Credential Access | 15 | T1552.001/.004 Credentials in Files/Keys, T1555 Password Stores, T1003.001/.002/.005 LSASS/SAM/Cached Creds, T1555.003 Browser Creds |
| 7 | Discovery | 18 | T1082 System Info, T1057 Process, T1033 Owner, T1016 Network Config, T1087 Account, T1069 Groups, T1135 Network Shares, T1518 Software |
| 8 | Lateral Movement | 9 | T1021.001 RDP (3 variants), T1021.002 SMB (3 variants), T1021.006 WinRM (2 variants) |
| 9 | Collection | 6 | T1113 Screen Capture, T1005 Local Data, T1074.001 Data Staging, T1560.001 Archive, T1115 Clipboard |
| 10 | Command and Control | 8 | T1105 Ingress Tool Transfer (6 methods: certutil, IWR, bitsadmin, curl, wget), T1071.001 HTTP C2 |
| 11 | Exfiltration | 6 | T1030 Data Transfer Size Limits, T1041 Exfiltration Over C2, T1048.003 Alt Protocol (FTP, HTTP, DNS) |
| 12 | Impact | 10 | T1486 Data Encryption, T1489 Service Stop, T1490 Inhibit Recovery (bcdedit, vssadmin, wmic, wbadmin) |
| 13 | Advanced Bypass | 8 | T1574.002 DLL Side-Loading, T1562.001 AMSI Bypass, T1555.004 DPAPI, T1546.003 WMI Persistence, T1134 Token Escalation |

### Linux (36 techniques)

| Category | Tests | Key Techniques |
|----------|-------|----------------|
| Discovery | 8 | uname, id, cat /etc/passwd, ip addr, ss/netstat, ps aux, crontab -l, find SUID |
| Execution | 4 | Bash reverse shell, Python reverse shell, cron execution, at job |
| Persistence | 5 | .bashrc backdoor, cron persistence, systemd service, SSH authorized_keys, LD_PRELOAD |
| Privilege Escalation | 4 | SUID exploitation, sudo misconfiguration, kernel exploit recon, capability abuse |
| Credential Access | 4 | /etc/shadow, SSH key theft, bash history, AWS credentials |
| Defense Evasion | 4 | Timestomping, log clearing, hidden files, file permission manipulation |
| Lateral Movement | 2 | SSH pivoting, SCP file transfer |
| Collection | 2 | tar archive, /tmp staging |
| Exfiltration | 3 | curl exfil, DNS exfil, netcat transfer |

Each technique definition (YAML) includes:
- MITRE ATT&CK tactic and technique ID
- Atomic test commands (Windows and Linux)
- Expected output for demo mode
- Risk level (High / Medium / Low)
- Mapped Sigma detection rule
- Cleanup/reversal commands

## Playbooks

| Playbook | Description | Phases | Tests |
|----------|-------------|--------|-------|
| `comprehensive_attack_simulation.yml` | Full 13-phase kill chain exercise | 13 | 144 |
| `full_attack_lifecycle.yml` | End-to-end attack lifecycle from initial access to impact | 8 | ~40 |
| `initial_foothold.yml` | Discovery through persistence (recon, cred harvesting, establish foothold) | 3 | ~15 |
| `lateral_movement_chain.yml` | Pivot across hosts using discovered credentials | 4 | ~20 |

Write your own playbooks in YAML:

```yaml
name: custom_playbook
description: Your attack scenario
phases:
  - name: Reconnaissance
    techniques: [T1082, T1087.001, T1016]
    delay_seconds: 10
  - name: Credential Access
    techniques: [T1003.001, T1552.001]
    delay_seconds: 15
  - name: Lateral Movement
    techniques: [T1021.002, T1021.006]
    delay_seconds: 10
```

## Exercise report generator

Generate professional purple-team exercise reports matching the format used in real client deliverables. Reports include:

- **Cover page** with client name, date, and confidentiality marking
- **Table of contents** with numbered sections
- **Executive summary** with detection coverage metrics
- **Methodology** section covering assessment environment, testing approach, tools, outcome classification, and detection layers
- **ATT&CK scorecard** -- color-coded technique grid organized by tactic (green = blocked, teal = alerted, red = not detected)
- **Key metrics** with pie chart, risk distribution, and per-phase breakdown table
- **Technique detection breakdown** with stacked bar chart showing outcome distribution by phase
- **Overall evaluation** with progress bars showing campaign completion and outcome ratios
- **SIEM detection coverage** with separate detection metrics
- **Operator log** -- detailed per-test evidence including MITRE ID, command executed, execution status, EDR outcome, SIEM rule match, risk level, blocked-by detail, and recommendation
- **Appendix** with ATT&CK Navigator-style heatmap and complete test case listing

All charts are inline SVG (no external dependencies). Reports are print-friendly with proper page breaks for PDF export.

```bash
# Generate a demo report with 144 synthetic test cases
attack-sim-server demo-report --client "Your Organization" -o report.html

# Custom date
attack-sim-server demo-report --client "Acme Corp" --date "January 2027" -o acme_report.html
```

## Architecture

```
                 +-----------------------+
                 |     Flask C2 Server   |
                 |  - Campaign engine    |
                 |  - Technique library  |
                 |  - Agent manager      |
                 |  - Report generator   |
                 |  - REST API           |
                 |  - SQLite persistence |
                 +----------+------------+
                            |
              +-------------+-------------+
              |                           |
     +--------v--------+       +----------v------+
     |  Agent (Host A)  |       |  Agent (Host B)  |
     |  - Executor      |       |  - Executor      |
     |  - Collector     |       |  - Collector     |
     |  - Cleanup       |       |  - Cleanup       |
     |  - Transport     |       |  - Transport     |
     +-----------------+       +-----------------+
```

**Server components:**
- `app.py` -- Flask app factory, CLI entry point, demo data seeder
- `api.py` -- REST API blueprint (agents, campaigns, techniques, reports)
- `campaign.py` -- Campaign orchestration engine (create, start, record, complete)
- `technique_library.py` -- YAML technique loader with tactic/phase filtering
- `agent_manager.py` -- Agent registration, heartbeat tracking, status management
- `results.py` -- Detection gap analysis and coverage scoring
- `reporter.py` -- HTML campaign report with inline SVG charts
- `exercise_report.py` -- Professional exercise report generator (144 test cases, 13 phases)
- `models.py` -- SQLite persistence layer

**Agent components:**
- `agent.py` -- Main agent loop, registration, playbook pull, result push
- `executor.py` -- Atomic test execution (live mode runs real commands, demo mode returns synthetic output)
- `collector.py` -- Host information gathering for registration
- `cleanup.py` -- Technique reversal in LIFO order
- `transport.py` -- HTTP client for server communication

## Project structure

```
attack-simulation-framework/
  techniques/                  191 YAML technique definitions by tactic and platform
    initial_access/            5 techniques (T1566, T1091, T1204)
    execution/                 16 techniques (T1218, T1047, T1059)
    persistence/               16 techniques (T1547, T1053, T1543, T1136)
    privilege_escalation/      20 techniques (T1055, T1546, T1548, T1134)
    defense_evasion/           18 techniques (T1140, T1112, T1562, T1070, T1564, T1036)
    credential_access/         15 techniques (T1552, T1555, T1003)
    discovery/                 18 techniques (T1082, T1057, T1033, T1016, T1087)
    lateral_movement/          9 techniques (T1021)
    collection/                6 techniques (T1113, T1005, T1074, T1560, T1115)
    command_and_control/       8 techniques (T1105, T1071)
    exfiltration/              6 techniques (T1030, T1041, T1048)
    impact/                    10 techniques (T1486, T1489, T1490)
    advanced_bypass/           8 techniques (T1574, T1562, T1134)
    linux/                     36 techniques (discovery, execution, persistence, privesc, creds, evasion, lateral, collection, exfil)
  playbooks/                   4 attack chain playbook definitions
  src/attack_sim/
    common/
      models.py                Data models (Agent, Campaign, Technique, ExecutionResult)
      attack_mapping.py        MITRE ATT&CK tactic/technique mappings
    server/                    9 modules (app, api, campaign, techniques, agents, results, reports)
    agent/                     5 modules (agent, executor, collector, cleanup, transport)
  tests/                       110 pytest tests across 12 files
  docs/                        MkDocs documentation site
  Dockerfile                   Container deployment
  docker-compose.yml           Multi-container setup
```

## Quick start

### Install

```bash
git clone https://github.com/rumaiiis/attack-simulation-framework.git
cd attack-simulation-framework
pip install -r requirements.txt

# Or install as editable package
pip install -e .
```

### Run the server

```bash
# Start in demo mode (synthetic agents + completed campaign)
attack-sim-server --demo --port 8443

# Start with custom techniques directory
attack-sim-server --techniques-dir ./techniques --db-path ./data/server.db
```

### Deploy an agent

```bash
# Demo mode (synthetic execution, no real commands)
attack-sim-agent --server https://192.0.2.10:8443 --demo --tags web,dmz

# Live mode (real command execution -- lab environments only)
attack-sim-agent --server https://198.51.100.10:8443 --live --interval 15
```

### Generate an exercise report

```bash
# Professional HTML report with 144 test cases across 13 ATT&CK phases
attack-sim-server demo-report --client "Your Organization" -o exercise_report.html

# Open in browser and print to PDF for client delivery
```

### Use the REST API

```bash
# List registered agents
curl http://192.0.2.10:8443/api/agents

# Browse loaded techniques
curl http://192.0.2.10:8443/api/techniques

# Create and start a campaign
curl -X POST http://192.0.2.10:8443/api/campaigns \
  -H 'Content-Type: application/json' \
  -d '{"playbook": "initial_foothold", "agents": ["agent-01"]}'

# Get campaign results
curl http://192.0.2.10:8443/api/campaigns/<id>/results

# Get HTML report with SVG charts
curl http://192.0.2.10:8443/api/campaigns/<id>/report?format=html -o report.html
```

## Docker

```bash
# Build and run server
docker build -t attack-simulation-framework .
docker run --rm -p 8443:8443 attack-simulation-framework

# Run with docker-compose (server + agent)
docker-compose up

# Generate report from container
docker run --rm -v $(pwd)/output:/app/output attack-simulation-framework \
  attack-sim-server demo-report -o /app/output/report.html
```

## Sample output

```
$ attack-sim-server --demo --port 8443

[*] Attack Simulation Framework v1.0
[*] Loaded 191 techniques across 13 tactics (155 Windows + 36 Linux)
[*] Loaded 4 playbooks
[*] Demo mode: synthetic agents and execution
[*] Server listening on https://192.0.2.10:8443

[+] Agent registered: agent-ws01 (192.0.2.50, tags: workstation,demo)
[+] Agent registered: agent-dc01 (192.0.2.51, tags: domain-controller,demo)

[*] Campaign started: initial_foothold (2 agents, 3 phases)

Phase 1: Reconnaissance
  T1087.001 Local Account Discovery    agent-ws01   [SUCCESS]  detected
  T1082    System Info Discovery        agent-ws01   [SUCCESS]  detected
  T1018    Remote System Discovery      agent-ws01   [SUCCESS]  missed

Phase 2: Credential Access
  T1003.001 LSASS Memory Dump          agent-ws01   [BLOCKED]  detected
  T1558.003 Kerberoasting              agent-dc01   [SUCCESS]  missed

Phase 3: Persistence
  T1547.001 Registry Run Keys          agent-ws01   [SUCCESS]  detected
  T1053.005 Scheduled Task             agent-dc01   [SUCCESS]  detected

Campaign complete: 7 techniques | 5 success, 1 blocked, 0 error
Detection coverage: 71.4% (5/7 detected)
Detection gaps: T1018, T1558.003
HTML report saved to output/campaign_report.html
```

```
$ attack-sim-server demo-report --client "Acme Corp" -o acme_report.html

Exercise report generated: acme_report.html
(144 test cases | 13 ATT&CK phases | 60+ inline SVG charts)
```

## Outcome classification

| Outcome | Color | Meaning |
|---------|-------|---------|
| **Blocked** | Green | Technique prevented by endpoint security (ASR, AMSI, AV) before execution |
| **Alerted** | Teal | Technique executed but detected -- EDR raised an alert |
| **Not Detected** | Red | Technique executed without EDR alert -- potential detection gap |

Risk levels (High / Medium / Low) are assigned based on ATT&CK tactic -- credential theft and lateral movement are High, execution and persistence are Medium, discovery and C2 setup are Low.

## Safety

- All demo outputs use **synthetic data** -- RFC 5737 addresses (192.0.2.x, 198.51.100.x), `.test` domains, and fictional hostnames
- **Live mode** runs actual commands and should only be used in isolated lab environments with explicit authorization
- Agent cleanup module reverses technique side effects in LIFO order
- No production systems should ever be targeted

## Tests

```bash
# Run full test suite (110 tests)
make test

# Run with coverage
python3 -m pytest tests/ -v --cov=attack_sim --cov-report=term-missing

# Run specific test file
python3 -m pytest tests/test_exercise_report.py -v
```

## Related projects

- [detection-as-code](https://github.com/rumaiiis/detection-as-code) -- CI/CD pipeline for Sigma rule testing and SIEM deployment
- [sentinel-coverage-dashboard](https://github.com/rumaiiis/sentinel-coverage-dashboard) -- ATT&CK coverage mapping and gap analysis
- [attack-path-mapper](https://github.com/rumaiiis/attack-path-mapper) -- Identity attack path analysis with risk scoring
- [security-toolkit-demo](https://github.com/rumaiiis/security-toolkit-demo) -- Integration demos chaining tools into IR pipelines

## Author

**Rumais PP** -- Detection Engineer -- [rumaiiis.github.io](https://rumaiiis.github.io) -- [LinkedIn](https://www.linkedin.com/in/rumais-pp)

## License

MIT
