"""Loads and indexes YAML technique definitions."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from attack_sim.common.models import (
    AtomicTest,
    Detection,
    MitreMapping,
    Technique,
)


class TechniqueLibrary:
    def __init__(self) -> None:
        self._techniques: dict[str, Technique] = {}

    def load_techniques(self, dir_path: str) -> int:
        loaded = 0
        root = Path(dir_path)
        if not root.is_dir():
            return 0
        for yaml_file in root.rglob("*.yaml"):
            loaded += self._load_file(yaml_file)
        for yml_file in root.rglob("*.yml"):
            loaded += self._load_file(yml_file)
        return loaded

    def _load_file(self, path: Path) -> int:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
        except (yaml.YAMLError, OSError):
            return 0
        if data is None:
            return 0
        if isinstance(data, list):
            count = 0
            for item in data:
                if isinstance(item, dict) and "id" in item:
                    self._parse_technique(item)
                    count += 1
            return count
        if isinstance(data, dict) and "id" in data:
            self._parse_technique(data)
            return 1
        return 0

    def _parse_technique(self, data: dict[str, Any]) -> None:
        atomic_tests = []
        for t in data.get("atomic_tests", []):
            atomic_tests.append(
                AtomicTest(
                    name=t.get("name", ""),
                    command=t.get("command", ""),
                    cleanup=t.get("cleanup"),
                    elevation_required=t.get("elevation_required", False),
                    supported_platforms=t.get("supported_platforms", ["windows"]),
                )
            )

        det_data = data.get("detection", {}) or {}
        detection = Detection(
            sigma_rule=det_data.get("sigma_rule", ""),
            expected_logs=det_data.get("expected_logs", []),
        )

        mitre_data = data.get("mitre_attack", {}) or {}
        mitre = MitreMapping(
            tactic=mitre_data.get("tactic", ""),
            tactic_id=mitre_data.get("tactic_id", ""),
            technique=mitre_data.get("technique", ""),
            subtechnique=mitre_data.get("subtechnique", ""),
        )

        technique = Technique(
            id=data.get("id", ""),
            name=data.get("name", ""),
            tactic=data.get("tactic", ""),
            platform=data.get("platform", "windows"),
            description=data.get("description", ""),
            risk_level=data.get("risk_level", ""),
            demo_output=data.get("demo_output", ""),
            atomic_tests=atomic_tests,
            detection=detection,
            mitre_attack=mitre,
        )
        self._techniques[technique.id] = technique

    def get_technique(self, technique_id: str) -> Technique | None:
        return self._techniques.get(technique_id)

    def list_techniques(self) -> list[Technique]:
        return list(self._techniques.values())

    def filter_by_tactic(self, tactic: str) -> list[Technique]:
        tactic_lower = tactic.lower()
        return [
            t for t in self._techniques.values()
            if t.tactic.lower() == tactic_lower
        ]

    def filter_by_platform(self, platform: str) -> list[Technique]:
        platform_lower = platform.lower()
        return [
            t for t in self._techniques.values()
            if t.platform.lower() == platform_lower
        ]
