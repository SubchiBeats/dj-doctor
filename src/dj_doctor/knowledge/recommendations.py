"""Centralized fix recommendations, keyed by issue type.

Scanners reference these so the wording, commands and links stay consistent
across the console, JSON and HTML reports. Every command here is something the
*user* runs themselves — DJ Doctor never executes them. Most need an
Administrator terminal, which is called out where relevant.
"""

from __future__ import annotations

from typing import Any

# Power scheme GUIDs that ship on every Windows install.
POWER_PLAN_HIGH_PERFORMANCE = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
POWER_PLAN_BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"
POWER_PLAN_ULTIMATE = "e9a42b02-d5df-448d-aa00-03f14749eb61"

LATENCYMON_URL = "https://www.resplendence.com/latencymon"


RECOMMENDATIONS: dict[str, dict[str, Any]] = {
    "power_plan_not_performance": {
        "why": (
            "Balanced and Power Saver plans throttle the CPU and let it drop into "
            "low-power states, which causes audio dropouts and latency spikes mid-set."
        ),
        "fix": (
            "Switch to High Performance (or Ultimate Performance). In an admin "
            "terminal run:\n"
            f"  powercfg /setactive {POWER_PLAN_HIGH_PERFORMANCE}\n"
            "GUI: Control Panel -> Power Options -> select 'High performance'."
        ),
        "url": "",
    },
    "usb_selective_suspend": {
        "why": (
            "USB selective suspend lets Windows power down a USB port to save energy. "
            "On a DJ controller or interface that means a disconnect mid-performance."
        ),
        "fix": (
            "Disable it in the active power plan (admin terminal):\n"
            "  powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 "
            "48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0\n"
            "  powercfg /setactive SCHEME_CURRENT\n"
            "GUI: Power Options -> Change plan settings -> Advanced -> USB settings -> "
            "USB selective suspend -> Disabled."
        ),
        "url": "",
    },
    "usb_hub_power_management": {
        "why": (
            "'Allow the computer to turn off this device to save power' on a USB hub "
            "lets Windows cut power to everything downstream — the classic cause of a "
            "controller that disconnects partway through a set."
        ),
        "fix": (
            "Device Manager -> expand 'Universal Serial Bus controllers' -> for each "
            "'USB Root Hub' and 'Generic USB Hub' -> Properties -> Power Management -> "
            "UNCHECK 'Allow the computer to turn off this device to save power'. Repeat "
            "for every hub."
        ),
        "url": "",
    },
    "processor_min_state_low": {
        "why": (
            "A low minimum processor state lets the CPU idle down to very low clocks. "
            "The ramp back up adds latency that can glitch real-time audio."
        ),
        "fix": (
            "Raise the minimum processor state (admin terminal):\n"
            "  powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR "
            "893dee8e-2bef-41e0-89c6-b55d0929964c 100\n"
            "  powercfg /setactive SCHEME_CURRENT\n"
            "GUI: Power Options -> Advanced -> Processor power management -> Minimum "
            "processor state -> 100% (or ~50-100% if you want some power saving)."
        ),
        "url": "",
    },
    "pcie_aspm_enabled": {
        "why": (
            "PCI Express Active State Power Management can park links to PCIe USB "
            "controllers, contributing to dropouts and DPC latency."
        ),
        "fix": (
            "Set PCI Express link state power management to Off (admin terminal):\n"
            "  powercfg /setacvalueindex SCHEME_CURRENT 501a4d13-42af-4429-9fd1-a8218c268e20 "
            "ee12f906-d277-404b-b6da-e5fa1a576df5 0\n"
            "  powercfg /setactive SCHEME_CURRENT\n"
            "GUI: Power Options -> Advanced -> PCI Express -> Link State Power "
            "Management -> Off."
        ),
        "url": "",
    },
    "device_error_state": {
        "why": (
            "The device is present but Windows reports it in an error or disabled "
            "state, so your DJ software won't be able to use it."
        ),
        "fix": (
            "Right-click the device in Device Manager -> Enable (if disabled), or "
            "Uninstall device + unplug/replug to reinstall. Then run "
            "'pnputil /scan-devices' in an admin terminal. If it stays in error, try "
            "a different USB port (ideally a different root hub) and a known-good "
            "cable."
        ),
        "url": "",
    },
    "device_missing_manufacturer_driver": {
        "why": (
            "This device performs best with its manufacturer's driver/ASIO package, "
            "but it appears to be running on the generic Windows audio driver — which "
            "usually means higher latency and missing routing features."
        ),
        "fix": (
            "Download and install the official driver for this device from the "
            "manufacturer's site, then select its ASIO driver inside your DJ/DAW "
            "software's audio settings."
        ),
        "url": "",
    },
    "multiple_asio_drivers": {
        "why": (
            "More than one ASIO driver is installed (e.g. ASIO4ALL alongside a native "
            "device ASIO). Layering ASIO4ALL on top of a device that has its own ASIO "
            "adds latency and can cause exclusive-access conflicts."
        ),
        "fix": (
            "In your DJ/DAW software, select your device's NATIVE ASIO driver, not "
            "ASIO4ALL. Keep ASIO4ALL only for devices that have no ASIO of their own."
        ),
        "url": "",
    },
    "audio_service_disabled": {
        "why": (
            "A core audio / Plug-and-Play service is set to Disabled. With these off, "
            "Windows can't build audio endpoints or detect USB devices — your "
            "controller simply won't appear. This is the tell-tale fingerprint of an "
            "optimizer that 'cleaned up' essential services."
        ),
        "fix": (
            "Re-enable the service (admin terminal). For example for Windows Audio:\n"
            "  sc config Audiosrv start= auto\n"
            "  net start Audiosrv\n"
            "Also ensure: AudioEndpointBuilder, PlugPlay, and hidserv are set to "
            "automatic. Then run 'pnputil /scan-devices'."
        ),
        "url": "",
    },
    "usb_audio_class_disabled": {
        "why": (
            "The USB Audio class driver service is disabled, so class-compliant "
            "controllers and interfaces (most modern DJ gear) cannot load at all."
        ),
        "fix": (
            "Re-enable it (admin terminal):\n"
            "  sc config usbaudio start= demand\n"
            "  sc config usbaudio2 start= demand\n"
            "Then unplug/replug the device or run 'pnputil /scan-devices'."
        ),
        "url": "",
    },
    "fast_startup_enabled": {
        "why": (
            "Windows Fast Startup hibernates the kernel instead of fully shutting "
            "down. After a 'shutdown', USB controllers may not re-enumerate cleanly, "
            "so a device that worked yesterday is missing today until a full restart."
        ),
        "fix": (
            "Turn it off: Control Panel -> Power Options -> 'Choose what the power "
            "buttons do' -> 'Change settings that are currently unavailable' -> uncheck "
            "'Turn on fast startup'. (A full Restart already bypasses Fast Startup.)"
        ),
        "url": "",
    },
    "high_latency_driver": {
        "why": (
            "This driver is a known source of high DPC latency on Windows, which "
            "shows up as audio crackle, pops and dropouts even when the system looks "
            "idle."
        ),
        "fix": (
            "Update or replace the driver with the chipset vendor's plain version "
            "(avoid 'suite' bundles). Confirm the actual latency impact with "
            "LatencyMon before and after."
        ),
        "url": LATENCYMON_URL,
    },
    "high_cpu_process": {
        "why": (
            "A background process is using enough CPU that it could starve the "
            "real-time audio thread and cause dropouts during a set."
        ),
        "fix": (
            "Close the process before performing, or check why it's busy (a sync "
            "client, indexer, or updater is a common culprit). Use a clean, "
            "minimal-background environment for gigs."
        ),
        "url": "",
    },
    "usbstor_disabled": {
        "why": (
            "USB mass-storage support (USBSTOR) is disabled. This doesn't affect "
            "audio directly, but it's a strong sign an optimizer or security policy "
            "has been editing USB-related services — and it may have touched audio too."
        ),
        "fix": (
            "If you didn't intend to block USB drives, re-enable it (admin terminal):\n"
            "  sc config USBSTOR start= demand\n"
            "Then review whether other USB/audio services were changed."
        ),
        "url": "",
    },
}


def get(key: str) -> dict[str, Any]:
    """Return a recommendation by key, or an empty template if unknown."""
    return RECOMMENDATIONS.get(key, {"why": "", "fix": "", "url": ""})
