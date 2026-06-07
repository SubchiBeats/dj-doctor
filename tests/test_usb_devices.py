"""Tests for USB device enumeration analysis and the device knowledge base."""

from __future__ import annotations

from dj_doctor.knowledge.known_devices import find_device, parse_vid_pid
from dj_doctor.models import Severity
from dj_doctor.scanner import usb_devices


def test_parse_vid_pid():
    assert parse_vid_pid(r"USB\VID_2B73&PID_0031\5&AB") == ("2B73", "0031")
    assert parse_vid_pid("nonsense") is None
    assert parse_vid_pid("") is None


def test_find_device_by_vidpid():
    dev = find_device(hardware_id=r"USB\VID_2B73&PID_0031\x")
    assert dev is not None
    assert dev["name"] == "Pioneer DDJ-SB3"


def test_find_device_by_name_fallback():
    # Even with an unknown PID, the name should match.
    dev = find_device(name="Pioneer DDJ-SB3", hardware_id=r"USB\VID_FFFF&PID_FFFF")
    assert dev is not None
    assert dev["brand"] == "Pioneer DJ"


def test_find_device_unknown_returns_none():
    assert find_device(name="Acme Frobnicator 9000") is None


def test_ok_device_reports_ok_and_known_note(usb_device_ok):
    result = usb_devices.analyze(usb_device_ok)
    severities = {f.severity for f in result.findings}
    assert Severity.OK in severities
    # A device-specific INFO note should be attached.
    assert any(f.severity is Severity.INFO and "Known device" in f.title for f in result.findings)


def test_error_device_flagged_critical(usb_device_error):
    result = usb_devices.analyze(usb_device_error)
    crits = [f for f in result.findings if f.severity is Severity.CRITICAL]
    assert crits
    assert "STATUS: ERROR" in crits[0].title.upper()
    assert crits[0].fix  # actionable


def test_no_audio_device_is_info():
    # A random USB device that isn't audio should yield the "none found" INFO.
    devices = [
        {
            "name": "USB Mass Storage Device",
            "instance_id": r"USB\VID_0781&PID_5567\x",
            "class": "DiskDrive",
            "status": "OK",
            "service": "USBSTOR",
        }
    ]
    result = usb_devices.analyze(devices)
    assert len(result.findings) == 1
    assert result.findings[0].severity is Severity.INFO
    assert "No USB audio devices" in result.findings[0].title


def test_is_audio_device_matches_known_by_name():
    assert usb_devices.is_audio_device(
        {"name": "Traktor Kontrol S4", "instance_id": "", "class": "", "service": ""}
    )
