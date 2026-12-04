"""MITRE ATT&CK tactic and technique mapping."""

from __future__ import annotations

TACTICS: dict[str, str] = {
    "TA0001": "Initial Access",
    "TA0002": "Execution",
    "TA0003": "Persistence",
    "TA0004": "Privilege Escalation",
    "TA0005": "Defense Evasion",
    "TA0006": "Credential Access",
    "TA0007": "Discovery",
    "TA0008": "Lateral Movement",
    "TA0009": "Collection",
    "TA0010": "Exfiltration",
    "TA0011": "Command and Control",
    "TA0040": "Impact",
}

TACTIC_SHORT: dict[str, str] = {
    "initial_access": "TA0001",
    "execution": "TA0002",
    "persistence": "TA0003",
    "privilege_escalation": "TA0004",
    "defense_evasion": "TA0005",
    "credential_access": "TA0006",
    "discovery": "TA0007",
    "lateral_movement": "TA0008",
    "collection": "TA0009",
    "exfiltration": "TA0010",
    "command_and_control": "TA0011",
    "impact": "TA0040",
}

TACTIC_ORDER: list[str] = [
    "TA0001", "TA0002", "TA0003", "TA0004", "TA0005", "TA0006",
    "TA0007", "TA0008", "TA0009", "TA0010", "TA0011", "TA0040",
]


def tactic_name(tactic_id: str) -> str:
    return TACTICS.get(tactic_id, tactic_id)


def tactic_id_from_name(name: str) -> str:
    key = name.lower().replace(" ", "_").replace("-", "_")
    return TACTIC_SHORT.get(key, "")


def technique_tactic(technique_id: str) -> str:
    """Best-effort tactic lookup from technique ID prefix."""
    prefix_map: dict[str, str] = {
        "T1087": "TA0007",
        "T1082": "TA0007",
        "T1018": "TA0007",
        "T1003": "TA0006",
        "T1558": "TA0006",
        "T1059": "TA0002",
        "T1021": "TA0008",
        "T1547": "TA0003",
        "T1053": "TA0003",
        "T1070": "TA0005",
        "T1562": "TA0005",
        "T1027": "TA0005",
        "T1078": "TA0005",
        "T1105": "TA0011",
        "T1048": "TA0010",
        "T1486": "TA0040",
    }
    base = technique_id.split(".")[0]
    return prefix_map.get(base, "")
