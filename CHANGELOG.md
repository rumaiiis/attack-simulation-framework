# Changelog

## 0.3.0

- Add YAML-based playbook engine with multi-phase campaign support
- Add technique library covering discovery, credential access, persistence, defense evasion, and lateral movement
- Include full attack lifecycle, initial foothold, and lateral movement chain playbooks

## 0.2.0

- Add demo mode with synthetic execution output for safe purple team exercises
- Add cleanup manager to revert technique side-effects after execution
- Add detection simulation with randomized EDR/SIEM source attribution

## 0.1.0

- Initial release
- Agent-server architecture with heartbeat and polling loop
- Technique executor supporting MITRE ATT&CK mapped atomic tests
- System information collector for agent registration
- HTTP transport layer with retry logic and API key authentication
