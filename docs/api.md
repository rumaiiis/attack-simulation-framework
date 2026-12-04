# API Reference

## Data Models

### `AgentInfo`

Represents a registered agent.

```python
@dataclass
class AgentInfo:
    agent_id: str          # auto-generated UUID prefix
    hostname: str
    ip_address: str
    os_type: str           # "windows", "linux"
    os_version: str
    username: str
    status: AgentStatus    # registered, active, idle, dead
    last_heartbeat: datetime
    registered_at: datetime
    tags: list[str]        # e.g. ["workstation", "dmz"]
```

### `Technique`

A single ATT&CK technique with atomic tests and detection rules.

```python
@dataclass
class Technique:
    id: str                        # e.g. "T1087.001"
    name: str
    tactic: str                    # e.g. "discovery"
    platform: str                  # e.g. "windows"
    description: str
    atomic_tests: list[AtomicTest]
    detection: Detection           # sigma rule + expected logs
    mitre_attack: MitreMapping
```

### `ExecutionResult`

Result of running a single technique on an agent.

```python
@dataclass
class ExecutionResult:
    technique_id: str
    technique_name: str
    test_name: str
    agent_id: str
    result: TechniqueResult  # success, blocked, error, skipped, pending
    output: str
    error: str
    duration_ms: int
    timestamp: datetime
    detected: bool
    detection_source: str    # e.g. "Sysmon EventID 1"
```

### `Campaign`

A campaign ties a playbook to agents and collects results.

```python
@dataclass
class Campaign:
    campaign_id: str
    playbook_name: str
    status: CampaignStatus   # pending, running, completed, aborted
    target_agents: list[str]
    results: list[ExecutionResult]
    started_at: datetime | None
    completed_at: datetime | None
    current_phase: str
```

Key methods:

- `success_rate()` -- percentage of techniques that succeeded
- `detection_rate()` -- percentage of completed techniques that were detected
- `duration_seconds()` -- campaign wall-clock time

### `Playbook` / `PlaybookPhase`

```python
@dataclass
class Playbook:
    name: str
    description: str
    author: str
    version: str
    phases: list[PlaybookPhase]

@dataclass
class PlaybookPhase:
    name: str                # e.g. "Reconnaissance"
    techniques: list[str]    # technique IDs
    delay_seconds: int       # pause between phases
```

## Server Components

### `AgentManager`

Handles agent registration, heartbeat tracking, and stale agent detection.

- `register_agent(info: AgentInfo) -> str` -- returns agent_id
- `heartbeat(agent_id: str) -> bool`
- `list_active_agents() -> list[AgentInfo]`
- `get_agent(agent_id: str) -> AgentInfo | None`

### `CampaignEngine`

Creates campaigns, assigns techniques, records results.

- `create_campaign(playbook: Playbook, targets: list[str]) -> Campaign`
- `start_campaign(campaign_id: str) -> bool`
- `record_result(campaign_id: str, result: ExecutionResult) -> bool`
- `complete_campaign(campaign_id: str) -> bool`
- `abort_campaign(campaign_id: str) -> bool`

### `TechniqueLibrary`

Loads YAML technique definitions and provides filtering.

- `load_techniques(directory: str) -> int` -- returns count loaded
- `list_techniques() -> list[Technique]`
- `get_technique(technique_id: str) -> Technique | None`
- `filter_by_tactic(tactic: str) -> list[Technique]`
- `filter_by_platform(platform: str) -> list[Technique]`

### `ResultsAnalyzer`

Computes detection coverage and gap analysis from campaign results.

- `generate_report_data(campaign: Campaign) -> dict`

### `ReportGenerator`

Produces HTML reports with inline SVG charts (campaign timeline, ATT&CK heatmap, technique results, detection gap analysis).

- `generate(campaign: Campaign, data: dict, output_path: str)`

## Agent Components

### `AttackAgent`

Main agent loop. Registers with server, executes techniques, reports results.

- `start()` -- begin agent lifecycle
- `stop()` -- graceful shutdown with cleanup

### `TechniqueExecutor`

Runs atomic tests. In demo mode, returns synthetic results.

- `execute(technique: Technique) -> ExecutionResult`

### `CleanupManager`

Tracks and reverses technique side effects in LIFO order.

- `register_cleanup(technique_id: str, command: str)`
- `run_all_cleanups() -> dict[str, bool]`
