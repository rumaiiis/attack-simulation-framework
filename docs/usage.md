# Usage

## Server CLI

```bash
attack-sim-server [OPTIONS]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--host` | `0.0.0.0` | Bind address |
| `--port` | `8443` | Listen port |
| `--demo` | off | Populate synthetic demo data on startup |
| `--db-path` | `./data/server.db` | SQLite database path |
| `--techniques-dir` | `./techniques` | YAML techniques directory |

```bash
# Production-style launch with custom paths
attack-sim-server --techniques-dir ./techniques --db-path ./data/prod.db --port 9443
```

## Agent CLI

```bash
attack-sim-agent [OPTIONS]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--server` | `https://192.0.2.10:8443` | Server URL |
| `--demo` | on | Run with synthetic data (no real commands) |
| `--live` | off | Execute real commands (disables demo) |
| `--interval` | `30` | Heartbeat/poll interval in seconds |
| `--tags` | (none) | Comma-separated agent tags (e.g. `web,dmz`) |
| `-v, --verbose` | off | Debug logging |

```bash
# Live mode against a lab target
attack-sim-agent --server https://198.51.100.10:8443 --live --interval 15 --tags server,internal
```

## REST API

Base URL: `http://<host>:<port>/api/`

### Agents

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/agents/register` | Register a new agent |
| POST | `/api/agents/<id>/heartbeat` | Send heartbeat |
| GET | `/api/agents` | List active agents |
| GET | `/api/agents/<id>` | Get agent details |

### Campaigns

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/campaigns` | Create a campaign |
| GET | `/api/campaigns` | List all campaigns |
| GET | `/api/campaigns/<id>` | Get campaign status |
| POST | `/api/campaigns/<id>/start` | Start a campaign |
| POST | `/api/campaigns/<id>/abort` | Abort a running campaign |
| POST | `/api/campaigns/<id>/results` | Submit execution result |
| GET | `/api/campaigns/<id>/report` | Get report (json or html) |
| GET | `/api/campaigns/compare` | Compare two campaigns |

### Techniques

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/techniques` | List all techniques |
| GET | `/api/techniques/<id>` | Get technique details |

Filter techniques with `?tactic=discovery` or `?platform=windows`.

### Statistics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats/techniques` | Success/detection rates per technique |
| GET | `/api/stats/trend` | Campaign trend data over time |
| GET | `/api/stats/least-detected` | Least-detected techniques (top N) |

### Schedules

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/schedules` | Create a campaign schedule |
| GET | `/api/schedules` | List schedules |
| GET | `/api/schedules/<id>` | Get schedule details |
| POST | `/api/schedules/<id>/pause` | Pause a schedule |
| POST | `/api/schedules/<id>/resume` | Resume a schedule |
| DELETE | `/api/schedules/<id>` | Delete a schedule |

### Agent Groups

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/groups` | List agent groups |
| POST | `/api/groups` | Create a group |
| GET | `/api/groups/<name>/agents` | List agents in a group |
| POST | `/api/groups/plan` | Build multi-group targeting plan |
