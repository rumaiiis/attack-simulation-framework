# Getting Started

## Requirements

- Python 3.9+
- pip

## Installation

```bash
git clone https://github.com/rumaiiis/attack-simulation-framework.git
cd attack-simulation-framework
pip install -r requirements.txt
pip install -e .
```

For development (linting, type checking, testing):

```bash
pip install -r requirements-dev.txt
pre-commit install
```

## Run the demo

Start the server in demo mode. This populates synthetic agents and a completed campaign:

```bash
attack-sim-server --demo --port 8443
```

In a separate terminal, start an agent in demo mode:

```bash
attack-sim-agent --server https://192.0.2.10:8443 --demo --tags web,dmz
```

The agent runs 5 techniques from the demo set, prints results, and cleans up.

## Generate a report

With the demo server running:

```bash
curl http://192.0.2.10:8443/api/campaigns -s | python -m json.tool
```

Grab the campaign ID from the output and fetch the HTML report:

```bash
curl http://192.0.2.10:8443/api/campaigns/<id>/report?format=html -o report.html
```

## Run tests

```bash
make test
```

85 tests across 10 files. Coverage report included.
