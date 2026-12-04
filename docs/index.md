# Attack Simulation Framework

Agent-based adversary emulation platform for purple team exercises. Runs controlled MITRE ATT&CK technique sequences against lab hosts and measures detection coverage.

## What it does

- **Technique library** -- YAML definitions for 12 ATT&CK techniques with atomic tests, expected log sources, and inline Sigma rules
- **Playbooks** -- ordered phase sequences (recon, credential access, lateral movement, persistence) with configurable delays
- **Agent/server model** -- lightweight agents register with a Flask server, pull playbooks, execute techniques, report results
- **Detection scoring** -- tracks success/blocked/error per technique and whether the SIEM caught it
- **Campaign comparison** -- diff two campaign runs to track detection improvement
- **Agent groups** -- tag-based targeting to run technique subsets on specific host groups
- **Demo mode** -- synthetic outputs for every technique so you can test the pipeline without touching real endpoints

## Techniques

12 techniques across 6 ATT&CK tactics: Discovery, Execution, Credential Access, Lateral Movement, Persistence, Defense Evasion.

3 playbooks: initial foothold, lateral movement chain, full attack lifecycle.

## Quick links

- [Getting Started](getting-started.md) -- install and run your first campaign
- [Usage](usage.md) -- server CLI, agent CLI, REST API
- [Architecture](architecture.md) -- how the server and agent communicate
- [API Reference](api.md) -- data models and key classes
