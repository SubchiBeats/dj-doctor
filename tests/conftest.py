"""Shared pytest fixtures: mock 'system snapshots' for repeatable, OS-agnostic tests.

None of these tests touch the real Windows APIs — they feed the pure ``analyze``
functions hand-built data representing common real-world scenarios.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def clean_services():
    """A tidy machine: only benign services running."""
    return [
        {"name": "Audiosrv", "display_name": "Windows Audio", "state": "Running", "start_mode": "Auto"},
        {"name": "AudioEndpointBuilder", "display_name": "Windows Audio Endpoint Builder", "state": "Running", "start_mode": "Auto"},
        {"name": "PlugPlay", "display_name": "Plug and Play", "state": "Running", "start_mode": "Auto"},
        {"name": "Spooler", "display_name": "Print Spooler", "state": "Running", "start_mode": "Auto"},
    ]


@pytest.fixture
def tunedpc_services(clean_services):
    """The author's real scenario: TunedPC running and breaking things."""
    return clean_services + [
        {"name": "TunedPCSvc", "display_name": "TunedPC Service", "state": "Running", "start_mode": "Auto"},
    ]


@pytest.fixture
def multi_conflict_services(clean_services):
    """Multiple offenders at once."""
    return clean_services + [
        {"name": "NahimicService", "display_name": "Nahimic service", "state": "Running", "start_mode": "Auto"},
        {"name": "RzActionSvc", "display_name": "Razer Cortex Service", "state": "Running", "start_mode": "Auto"},
        {"name": "WRSVC", "display_name": "Webroot SecureAnywhere", "state": "Running", "start_mode": "Auto"},
        # present but stopped -> should be downgraded to INFO, not its native severity
        {"name": "AdvancedSystemCareService9", "display_name": "Advanced SystemCare Service", "state": "Stopped", "start_mode": "Manual"},
    ]


@pytest.fixture
def clean_processes():
    return [
        {"name": "explorer.exe", "pid": 1000, "cpu": 1.0},
        {"name": "serato_dj.exe", "pid": 1200, "cpu": 8.0},
    ]


@pytest.fixture
def conflict_processes(clean_processes):
    return clean_processes + [
        {"name": "tunedpc.exe", "pid": 2000, "cpu": 3.0},
        {"name": "icue.exe", "pid": 2100, "cpu": 2.0},
        {"name": "indexer.exe", "pid": 2200, "cpu": 60.0},  # CPU hog
    ]


@pytest.fixture
def usb_device_ok():
    return [
        {
            "name": "Pioneer DDJ-SB3",
            "instance_id": r"USB\VID_2B73&PID_0031\5&ABCDEF",
            "class": "MEDIA",
            "status": "OK",
            "problem": 0,
            "service": "usbaudio",
            "manufacturer": "Pioneer",
            "driver_version": "10.0.19041.1",
        }
    ]


@pytest.fixture
def usb_device_error():
    return [
        {
            "name": "Pioneer DDJ-SB3",
            "instance_id": r"USB\VID_2B73&PID_0031\5&ABCDEF",
            "class": "MEDIA",
            "status": "Error",
            "problem": 10,
            "service": "usbaudio",
            "manufacturer": "Pioneer",
            "driver_version": "10.0.19041.1",
        }
    ]
