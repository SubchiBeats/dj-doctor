"""Tests for the service conflict scanner's analysis logic."""

from __future__ import annotations

from dj_doctor.models import Severity
from dj_doctor.scanner import services


def test_clean_system_reports_ok(clean_services):
    result = services.analyze(clean_services)
    assert result.key == "services"
    assert len(result.findings) == 1
    assert result.findings[0].severity is Severity.OK


def test_tunedpc_flagged_critical(tunedpc_services):
    result = services.analyze(tunedpc_services)
    crits = [f for f in result.findings if f.severity is Severity.CRITICAL]
    assert any("TunedPC" in f.title for f in crits)
    # The critical finding must carry an actionable fix.
    tuned = next(f for f in crits if "TunedPC" in f.title)
    assert tuned.fix
    assert "TunedPCSvc" in tuned.evidence["service_name"]


def test_multiple_conflicts_all_detected(multi_conflict_services):
    result = services.analyze(multi_conflict_services)
    names = " ".join(f.title for f in result.findings)
    assert "Nahimic" in names
    assert "Razer Cortex" in names
    assert "Webroot" in names


def test_stopped_conflict_downgraded_to_info(multi_conflict_services):
    result = services.analyze(multi_conflict_services)
    asc = next(f for f in result.findings if "Advanced SystemCare" in f.title)
    # Native severity is 'warning', but because it's Stopped it becomes INFO.
    assert asc.severity is Severity.INFO


def test_running_severity_preserved(multi_conflict_services):
    result = services.analyze(multi_conflict_services)
    nahimic = next(f for f in result.findings if "Nahimic" in f.title)
    assert nahimic.severity is Severity.WARNING  # Nahimic's native severity


def test_worst_severity_helper(tunedpc_services):
    result = services.analyze(tunedpc_services)
    assert result.worst is Severity.CRITICAL
