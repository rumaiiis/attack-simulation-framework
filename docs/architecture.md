# Architecture

## Overview

The framework has two components: a **server** that orchestrates campaigns and an **agent** deployed to target hosts.

```
┌─────────────────────────────────────────────────┐
│                   Server                         │
│                                                  │
│  Flask App                                       │
│  ├── API Blueprint (REST endpoints)              │
│  ├── AgentManager (registration, heartbeats)     │
│  ├── CampaignEngine (orchestration, results)     │
│  ├── TechniqueLibrary (YAML loader, filters)     │
│  ├── ResultsAnalyzer (gap analysis, scoring)     │
│  ├── ReportGenerator (HTML + SVG charts)         │
│  ├── GroupManager (tag-based agent groups)        │
│  ├── CampaignScheduler (cron-style scheduling)   │
│  ├── SuccessTracker (cross-campaign trends)       │
│  ├── ReportComparator (campaign diff)            │
│  └── ServerDB (SQLite persistence)               │
└──────────────────────┬──────────────────────────┘
                       │ HTTP/JSON
┌──────────────────────┴──────────────────────────┐
│                   Agent                          │
│                                                  │
│  AttackAgent                                     │
│  ├── SystemCollector (host info for registration)│
│  ├── TechniqueExecutor (runs atomic tests)       │
│  ├── CleanupManager (reverses side effects, LIFO)│
│  └── ServerTransport (HTTP client)               │
└─────────────────────────────────────────────────┘
```

## Data flow

1. Agent starts, collects system info via `SystemCollector`, registers with server
2. Server stores agent in `AgentManager`, begins heartbeat tracking
3. Operator creates a campaign via REST API with a playbook and target agents
4. Campaign engine assigns techniques to agents phase by phase
5. Agent polls for assignments, executes each technique via `TechniqueExecutor`
6. Results (success/blocked/error + detection status) are posted back to the server
7. `ResultsAnalyzer` computes detection coverage and gap analysis
8. `ReportGenerator` produces HTML reports with inline SVG charts

## Technique format

Techniques are YAML files stored under `techniques/<tactic>/`:

```yaml
id: T1087.001
name: Account Discovery - Local Account
tactic: discovery
platform: windows
description: Enumerate local user accounts
atomic_tests:
  - name: Enumerate local accounts via net user
    command: net user
    cleanup: null
    elevation_required: false
detection:
  sigma_rule: |
    title: Local Account Enumeration
    logsource:
      product: windows
      category: process_creation
    detection:
      selection:
        CommandLine|contains: 'net user'
      condition: selection
  expected_logs:
    - source: Sysmon
      event_id: 1
```

## Playbook format

Playbooks define multi-phase attack chains:

```yaml
name: Initial Foothold
description: Discovery through persistence
phases:
  - name: Reconnaissance
    techniques: [T1087.001, T1082, T1018]
    delay_seconds: 5
  - name: Credential Access
    techniques: [T1003.001, T1558.003]
    delay_seconds: 10
```

## Demo vs live mode

In demo mode, the executor returns synthetic results without running real commands. All IPs use RFC 5737 ranges (192.0.2.x, 198.51.100.x), hostnames are fictional. Live mode executes actual commands and should only run in isolated lab environments.
