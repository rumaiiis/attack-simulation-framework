# Contributing

Contributions welcome. Here's how:

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/my-change`)
3. Make changes and add tests
4. Run the test suite (`make test`)
5. Commit with a clear message
6. Open a pull request

## Guidelines

- Follow existing code style
- Add tests for new features
- Keep PRs focused on a single change
- All test data must be synthetic -- no real IPs, domains, or org data

## Adding techniques

Create a YAML file under `techniques/<tactic>/`:

```yaml
id: T1234.001
name: Your Technique Name
tactic: discovery
platform: windows
description: What this technique does
atomic_tests:
  - name: Test name
    command: whoami
    cleanup: null
    elevation_required: false
detection:
  sigma_rule: |
    title: Your detection rule
    logsource:
      product: windows
      category: process_creation
    detection:
      selection:
        CommandLine|contains: 'whoami'
      condition: selection
```

Add matching test events in `tests/` to validate the technique loads and executes correctly.

## Reporting bugs

Open an issue with:
- What you expected
- What happened instead
- Steps to reproduce
- Python version and OS
