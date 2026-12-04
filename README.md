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
techniques/           YAML technique definitions by tactic
playbooks/            Attack chain playbook definitions
src/attack_sim/
  common/
    models.py         Data models (Agent, Campaign, Technique, ExecutionResult)
    attack_mapping.py MITRE ATT&CK tactic/technique mappings
  agent/
    executor.py       Runs atomic tests (real or demo mode)
    collector.py      Gathers execution telemetry
    cleanup.py        Reverses technique side effects
    transport.py      Agent-server communication
  server/             Campaign orchestration server
tests/                pytest test suite
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Run a playbook in demo mode (no real execution)
python -m attack_sim --playbook playbooks/initial_foothold.yml --demo

# Run against a lab target
python -m attack_sim --playbook playbooks/initial_foothold.yml --target 198.51.100.10

# List available techniques
python -m attack_sim --list-techniques

# Run a single technique
python -m attack_sim --technique T1087.001 --demo
```

## Safety

All demo outputs use synthetic data -- RFC 5737 addresses (198.51.100.x), .test domains, and fictional hostnames. Real execution mode runs actual commands and should only be used in isolated lab environments with explicit authorization.

## Tests

```bash
make test
```

## License

MIT
