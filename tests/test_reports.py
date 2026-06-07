"""Tests for report generation (JSON structure + HTML output) and analyzers."""

from __future__ import annotations

import json

from dj_doctor.models import CategoryResult, ScanReport, Severity
from dj_doctor.reporter.html_report import report_to_html
from dj_doctor.reporter.json_report import report_to_json
from dj_doctor.scanner import power_plan, processes, registry, usb_power


def _sample_report() -> ScanReport:
    cat = CategoryResult(key="services", label="Conflicting Services", icon="X")
    cat.add(Severity.CRITICAL, "TunedPC running", detail="bad", fix="re-enable Audiosrv")
    cat.add(Severity.OK, "All good")
    return ScanReport(
        system_info={"os": "Windows 11", "cpu": "Test CPU", "ram_total_gb": 16},
        categories=[cat],
        started_at="2026-06-06T12:00:00+00:00",
        finished_at="2026-06-06T12:00:05+00:00",
        app_version="1.0.0",
    )


def test_json_report_is_valid_and_structured():
    report = _sample_report()
    payload = json.loads(report_to_json(report))
    assert payload["app"] == "DJ Doctor"
    assert payload["summary"]["critical"] == 1
    assert payload["summary"]["ok"] == 1
    assert payload["categories"][0]["key"] == "services"
    assert payload["categories"][0]["findings"][0]["fix"] == "re-enable Audiosrv"
    assert payload["system_info"]["os"] == "Windows 11"


def test_html_report_contains_key_content():
    report = _sample_report()
    html = report_to_html(report)
    assert "<!DOCTYPE html>" in html
    assert "DJ Doctor" in html
    assert "TunedPC running" in html
    assert "re-enable Audiosrv" in html
    # Self-contained: no external stylesheet/script references.
    assert "<link" not in html
    assert "http-equiv" not in html.lower() or "charset" in html.lower()


def test_html_escapes_user_content():
    cat = CategoryResult(key="x", label="X")
    cat.add(Severity.INFO, "Device <script>alert(1)</script>")
    report = ScanReport(system_info={}, categories=[cat])
    html = report_to_html(report)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


# --- analyzer logic that doesn't need real Windows calls -------------------

def test_power_plan_balanced_warns():
    result = power_plan.analyze("Balanced", usb_suspend=1, proc_min=5, pcie_aspm=2)
    titles = [f.title for f in result.findings]
    assert any("Balanced" in t for t in titles)
    assert any("USB selective suspend is ENABLED" in t for t in titles)
    assert result.worst is Severity.CRITICAL  # selective suspend is critical


def test_power_plan_high_performance_ok():
    result = power_plan.analyze("High performance", usb_suspend=0, proc_min=100, pcie_aspm=0)
    assert all(f.severity in (Severity.OK, Severity.INFO) for f in result.findings)


def test_processes_flags_known_and_cpu_hog(conflict_processes):
    result = processes.analyze(conflict_processes)
    titles = " ".join(f.title for f in result.findings)
    assert "TunedPC" in titles
    assert "Corsair iCUE" in titles
    assert "High CPU usage" in titles


def test_processes_ignores_system_idle_process():
    # The System Idle Process reports the CPU's *idle* share — never a hog.
    procs = [
        {"name": "System Idle Process", "pid": 0, "cpu": 88.0},
        {"name": "explorer.exe", "pid": 100, "cpu": 2.0},
    ]
    result = processes.analyze(procs)
    assert not any("High CPU" in f.title for f in result.findings)


def test_usb_power_aggregates_duplicate_hub_names():
    hubs = [
        {"name": "Generic USB Hub", "instance_id": r"USB\VID_05E3&PID_0610\6&ABCD1234", "status": "OK"},
        {"name": "Generic USB Hub", "instance_id": r"USB\VID_05E3&PID_0610\7&11112222", "status": "OK"},
    ]
    power_mgmt = [
        {"instance_name": r"USB\VID_05E3&PID_0610\6&ABCD1234", "enable": True},
        {"instance_name": r"USB\VID_05E3&PID_0610\7&11112222", "enable": True},
    ]
    result = usb_power.analyze(hubs, power_mgmt)
    crits = [f for f in result.findings if f.severity is Severity.CRITICAL]
    # Two real hubs, but one aggregated finding with a count of 2.
    assert len(crits) == 1
    assert crits[0].evidence["count"] == 2


def test_usb_power_clean_reports_ok():
    hubs = [{"name": "USB Root Hub (USB 3.0)", "instance_id": r"USB\ROOT_HUB30\x", "status": "OK"}]
    result = usb_power.analyze(hubs, power_mgmt=[])
    assert any(f.severity is Severity.OK for f in result.findings)


def test_registry_disabled_audio_service_is_critical():
    data = {
        "services": {"Audiosrv": 4, "PlugPlay": 2, "usbaudio": 3},
        "hiberboot": 1,
        "usb_class_filters": {},
    }
    result = registry.analyze(data)
    crit = [f for f in result.findings if f.severity is Severity.CRITICAL]
    assert any("Windows Audio" in f.title for f in crit)
    # Fast Startup should be a warning.
    assert any("Fast Startup" in f.title for f in result.findings)


def test_registry_clean_reports_ok():
    data = {
        "services": {"Audiosrv": 2, "AudioEndpointBuilder": 2, "PlugPlay": 2, "usbaudio": 3},
        "hiberboot": 0,
        "usb_class_filters": {},
    }
    result = registry.analyze(data)
    assert any(f.severity is Severity.OK for f in result.findings)
    assert not any(f.severity is Severity.CRITICAL for f in result.findings)
