"""Tests for attack_sim.common.attack_mapping."""

from attack_sim.common.attack_mapping import (
    TACTIC_ORDER,
    TACTIC_SHORT,
    TACTICS,
    tactic_id_from_name,
    tactic_name,
    technique_tactic,
)


class TestTacticName:
    def test_known_tactic(self):
        assert tactic_name("TA0001") == "Initial Access"
        assert tactic_name("TA0007") == "Discovery"

    def test_unknown_returns_input(self):
        assert tactic_name("TA9999") == "TA9999"


class TestTacticIdFromName:
    def test_known_name(self):
        assert tactic_id_from_name("Initial Access") == "TA0001"
        assert tactic_id_from_name("Credential Access") == "TA0006"

    def test_unknown_name_returns_empty(self):
        assert tactic_id_from_name("Nonexistent Tactic") == ""


class TestTechniqueTactic:
    def test_known_technique(self):
        assert technique_tactic("T1087") == "TA0007"
        assert technique_tactic("T1087.001") == "TA0007"

    def test_unknown_technique(self):
        assert technique_tactic("T9999") == ""


class TestTacticOrder:
    def test_has_twelve_entries(self):
        assert len(TACTIC_ORDER) == 12

    def test_starts_with_initial_access(self):
        assert TACTIC_ORDER[0] == "TA0001"

    def test_ends_with_impact(self):
        assert TACTIC_ORDER[-1] == "TA0040"


class TestConsistency:
    def test_tactic_short_maps_to_valid_ids(self):
        for short_name, tac_id in TACTIC_SHORT.items():
            assert tac_id in TACTICS, f"{short_name} maps to unknown ID {tac_id}"

    def test_all_tactic_ids_in_order(self):
        for tac_id in TACTICS:
            assert tac_id in TACTIC_ORDER, f"{tac_id} missing from TACTIC_ORDER"
