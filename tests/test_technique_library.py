"""Tests for attack_sim.server.technique_library."""

import os
import textwrap

import pytest

from attack_sim.server.technique_library import TechniqueLibrary


def _write_technique_yaml(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(textwrap.dedent(content))


@pytest.fixture()
def lib_dir(tmp_path):
    _write_technique_yaml(
        str(tmp_path / "discovery" / "T1087.001.yml"),
        """\
        id: T1087.001
        name: Account Discovery -- Local
        tactic: discovery
        platform: windows
        description: Enumerate local accounts via net user.
        atomic_tests:
          - name: net_user_enum
            command: net user
        """,
    )
    _write_technique_yaml(
        str(tmp_path / "credential_access" / "T1003.001.yml"),
        """\
        id: T1003.001
        name: OS Credential Dumping -- LSASS Memory
        tactic: credential_access
        platform: windows
        description: Dump credentials from LSASS.
        atomic_tests:
          - name: procdump_lsass
            command: procdump -accepteula -ma lsass.exe lsass.dmp
            elevation_required: true
        """,
    )
    _write_technique_yaml(
        str(tmp_path / "discovery" / "T1082.yml"),
        """\
        id: T1082
        name: System Information Discovery
        tactic: discovery
        platform: linux
        description: Gather system information.
        atomic_tests:
          - name: uname_all
            command: uname -a
        """,
    )
    return tmp_path


class TestTechniqueLibrary:
    def test_load_techniques(self, lib_dir):
        lib = TechniqueLibrary()
        count = lib.load_techniques(str(lib_dir))
        assert count >= 3

    def test_get_by_id(self, lib_dir):
        lib = TechniqueLibrary()
        lib.load_techniques(str(lib_dir))
        t = lib.get_technique("T1087.001")
        assert t is not None
        assert t.name == "Account Discovery -- Local"

    def test_get_missing_returns_none(self, lib_dir):
        lib = TechniqueLibrary()
        lib.load_techniques(str(lib_dir))
        assert lib.get_technique("T9999") is None

    def test_filter_by_tactic(self, lib_dir):
        lib = TechniqueLibrary()
        lib.load_techniques(str(lib_dir))
        disc = lib.filter_by_tactic("discovery")
        ids = [t.id for t in disc]
        assert "T1087.001" in ids
        assert "T1082" in ids
        assert "T1003.001" not in ids

    def test_filter_by_platform(self, lib_dir):
        lib = TechniqueLibrary()
        lib.load_techniques(str(lib_dir))
        linux_techs = lib.filter_by_platform("linux")
        ids = [t.id for t in linux_techs]
        assert "T1082" in ids
        assert "T1087.001" not in ids

    def test_missing_directory(self, tmp_path):
        lib = TechniqueLibrary()
        count = lib.load_techniques(str(tmp_path / "nonexistent"))
        assert count == 0
        assert lib.list_techniques() == []

    def test_malformed_yaml(self, tmp_path):
        bad_file = tmp_path / "bad" / "broken.yml"
        _write_technique_yaml(str(bad_file), "{{{{not valid yaml")
        lib = TechniqueLibrary()
        lib.load_techniques(str(tmp_path))
        assert isinstance(lib.list_techniques(), list)

    def test_all_ids_unique(self, lib_dir):
        lib = TechniqueLibrary()
        lib.load_techniques(str(lib_dir))
        ids = [t.id for t in lib.list_techniques()]
        assert len(ids) == len(set(ids))
