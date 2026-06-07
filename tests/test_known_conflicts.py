"""Tests for the conflict-matching logic and knowledge-base integrity."""

from __future__ import annotations

import pytest

from dj_doctor.knowledge.known_conflicts import (
    KNOWN_CONFLICTS,
    match_processes,
    match_services,
)


def test_database_has_at_least_20_conflicts():
    assert len(KNOWN_CONFLICTS) >= 20


@pytest.mark.parametrize("entry", KNOWN_CONFLICTS, ids=lambda e: e["name"])
def test_every_conflict_is_well_formed(entry):
    # Required fields.
    for field in ("name", "type", "indicators", "severity", "description", "fix"):
        assert field in entry, f"{entry.get('name')} missing {field}"
    assert entry["severity"] in ("critical", "warning", "info")
    assert isinstance(entry["indicators"], dict)
    # Must have at least one fingerprint to match on.
    inds = entry["indicators"]
    assert inds.get("services") or inds.get("processes") or inds.get("registry_keys")
    # Descriptions and fixes should be real sentences, not stubs.
    assert len(entry["description"]) > 20
    assert len(entry["fix"]) > 10


def test_process_names_are_lowercase_with_exe():
    for entry in KNOWN_CONFLICTS:
        for proc in entry["indicators"].get("processes", []):
            assert proc == proc.lower(), f"{entry['name']}: '{proc}' should be lowercase"
            assert proc.endswith(".exe"), f"{entry['name']}: '{proc}' should end in .exe"


def test_match_services_finds_tunedpc():
    services = [{"name": "TunedPCSvc", "display_name": "TunedPC Service", "state": "Running"}]
    matches = match_services(services)
    assert len(matches) == 1
    assert matches[0]["conflict"]["name"] == "TunedPC"
    assert matches[0]["evidence"]["name"] == "TunedPCSvc"


def test_match_services_is_case_insensitive():
    services = [{"name": "tunedpcsvc", "display_name": "", "state": "Running"}]
    assert match_services(services)


def test_match_services_by_display_name():
    services = [{"name": "weird", "display_name": "Nahimic service", "state": "Running"}]
    matches = match_services(services)
    assert matches and matches[0]["conflict"]["name"].startswith("Nahimic")


def test_match_processes_finds_conflicts():
    procs = [{"name": "iCUE.exe", "pid": 5}, {"name": "explorer.exe", "pid": 6}]
    matches = match_processes(procs)
    assert any(m["conflict"]["name"] == "Corsair iCUE" for m in matches)


def test_clean_system_matches_nothing():
    assert match_services([{"name": "Spooler", "display_name": "Print Spooler", "state": "Running"}]) == []
    assert match_processes([{"name": "explorer.exe", "pid": 1}]) == []


def test_conflict_only_reported_once_per_software():
    # Even if multiple indicators of the same conflict are present, report once.
    services = [
        {"name": "TunedPCSvc", "display_name": "", "state": "Running"},
        {"name": "TunedPCMaintenance", "display_name": "", "state": "Running"},
    ]
    matches = match_services(services)
    assert len(matches) == 1
