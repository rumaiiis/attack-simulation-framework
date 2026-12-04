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
        "T1566": "TA0001",
        "T1091": "TA0001",
        "T1204": "TA0001",
        "T1218": "TA0002",
        "T1047": "TA0002",
        "T1059": "TA0002",
        "T1547": "TA0003",
        "T1053": "TA0003",
        "T1543": "TA0003",
        "T1136": "TA0003",
        "T1055": "TA0004",
        "T1546": "TA0004",
        "T1548": "TA0004",
        "T1134": "TA0004",
        "T1140": "TA0005",
        "T1112": "TA0005",
        "T1562": "TA0005",
        "T1070": "TA0005",
        "T1564": "TA0005",
        "T1036": "TA0005",
        "T1027": "TA0005",
        "T1197": "TA0005",
        "T1078": "TA0005",
        "T1552": "TA0006",
        "T1555": "TA0006",
        "T1003": "TA0006",
        "T1558": "TA0006",
        "T1087": "TA0007",
        "T1082": "TA0007",
        "T1018": "TA0007",
        "T1057": "TA0007",
        "T1033": "TA0007",
        "T1016": "TA0007",
        "T1049": "TA0007",
        "T1007": "TA0007",
        "T1518": "TA0007",
        "T1069": "TA0007",
        "T1201": "TA0007",
        "T1124": "TA0007",
        "T1135": "TA0007",
        "T1021": "TA0008",
        "T1113": "TA0009",
        "T1005": "TA0009",
        "T1074": "TA0009",
        "T1560": "TA0009",
        "T1115": "TA0009",
        "T1105": "TA0011",
        "T1071": "TA0011",
        "T1030": "TA0010",
        "T1041": "TA0010",
        "T1048": "TA0010",
        "T1486": "TA0040",
        "T1489": "TA0040",
        "T1490": "TA0040",
        "T1574": "TA0004",
        "T1200": "TA0001",
    }
    base = technique_id.split(".")[0]
    return prefix_map.get(base, "")
