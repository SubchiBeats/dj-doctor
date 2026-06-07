"""Generate docs/sample-report.html from representative mock data.

This produces a shareable example of DJ Doctor's HTML report *without* running a
real scan, so it contains no personal machine details. It mirrors the classic
"optimizer broke my controller" scenario from the project's origin story.

Run from the repo root:  python scripts/make_sample_report.py
"""

from __future__ import annotations

from pathlib import Path

from dj_doctor import __version__
from dj_doctor.models import CategoryResult, ScanReport, Severity
from dj_doctor.reporter.html_report import write_html_report


def _build() -> ScanReport:
    cats: list[CategoryResult] = []

    usb = CategoryResult(key="usb", label="USB Audio Devices", icon="🎛️")
    usb.add(
        Severity.OK,
        "Pioneer DDJ-SB3 [VID_2B73&PID_0031] — connected, status: OK",
        detail="Driver version 10.0.22621.1, service 'usbaudio'.",
    )
    usb.add(
        Severity.INFO,
        "Known device: Pioneer DDJ-SB3 (Pioneer DJ) — generic driver",
        detail="Class-compliant on Windows 10/11 — no separate driver needed. "
        "Common issues: PC optimizers disabling USB audio services, USB selective "
        "suspend causing mid-set disconnects.",
    )
    cats.append(usb)

    drivers = CategoryResult(key="drivers", label="Driver Health", icon="🧩")
    drivers.add(
        Severity.OK,
        "Pioneer DDJ-SB3 is using the generic USB audio class driver (correct for this device)",
        detail="Class-compliant — no manufacturer driver required.",
    )
    drivers.add(
        Severity.WARNING,
        "ASIO4ALL is installed alongside native ASIO driver(s): Focusrite USB ASIO",
        detail="Layering ASIO4ALL on top of a device that has its own ASIO adds "
        "latency and can cause exclusive-access conflicts.",
        fix="In your DJ/DAW software, select your device's NATIVE ASIO driver, not "
        "ASIO4ALL.",
    )
    cats.append(drivers)

    services = CategoryResult(key="services", label="Conflicting Services", icon="🛠️")
    services.add(
        Severity.CRITICAL,
        "TunedPC: 'TunedPC Service' (TunedPCSvc) — Running",
        detail="TunedPC aggressively disables Windows services it considers "
        "'unnecessary', including USB Audio class support, Windows Audio, and Plug "
        "and Play. This stops DJ controllers from being detected at all — the #1 "
        "cause of a controller that simply won't show up.",
        fix="Open TunedPC -> Services and re-enable 'Windows Audio', 'Windows Audio "
        "Endpoint Builder', 'Plug and Play', and 'Human Interface Device Service'. "
        "Or uninstall TunedPC, then run 'pnputil /scan-devices'.",
    )
    services.add(
        Severity.WARNING,
        "Nahimic / A-Volute: 'Nahimic service' (NahimicService) — Running",
        detail="Nahimic audio effects hook the audio stack at a low level and are "
        "notorious for latency spikes and conflicts with ASIO and pro USB interfaces.",
        fix="Disable the Nahimic service (services.msc -> Disabled) or uninstall "
        "'Nahimic' from Apps & Features.",
    )
    cats.append(services)

    power = CategoryResult(key="power", label="Power Configuration", icon="🔋")
    power.add(
        Severity.WARNING,
        "Active power plan is 'Balanced'",
        detail="Balanced and Power Saver plans throttle the CPU and let it drop into "
        "low-power states, which causes audio dropouts and latency spikes mid-set.",
        fix="powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
    )
    power.add(
        Severity.CRITICAL,
        "USB selective suspend is ENABLED",
        detail="USB selective suspend lets Windows power down a USB port to save "
        "energy. On a DJ controller that means a disconnect mid-performance.",
        fix="powercfg /setacvalueindex SCHEME_CURRENT "
        "2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0\n"
        "powercfg /setactive SCHEME_CURRENT",
    )
    power.add(Severity.OK, "Minimum processor state is 100%")
    cats.append(power)

    usbpower = CategoryResult(key="usbpower", label="USB Power Management", icon="🔌")
    usbpower.add(
        Severity.CRITICAL,
        "USB hub power management ENABLED: USB Root Hub (USB 3.0)",
        detail="'Allow the computer to turn off this device to save power' on a USB "
        "hub lets Windows cut power to everything downstream — the classic cause of a "
        "controller that disconnects partway through a set.",
        fix="Device Manager -> USB Root Hub -> Properties -> Power Management -> "
        "UNCHECK 'Allow the computer to turn off this device to save power'.",
    )
    usbpower.add(
        Severity.INFO,
        "USB controllers present: 2 xHCI (USB 3.x), 1 eHCI (USB 2.0)",
        detail="Some older DJ controllers are happiest on a USB 2.0 (eHCI) port.",
    )
    cats.append(usbpower)

    latency = CategoryResult(key="latency", label="DPC Latency Indicators", icon="⏱️")
    latency.add(
        Severity.WARNING,
        "Potential high-latency driver: Killer E2600 Gigabit Ethernet Controller",
        detail="Killer networking drivers are a frequent high-DPC-latency culprit, "
        "which shows up as audio crackle even when the system looks idle.",
        fix="Uninstall the Killer Control Center and use the plain Intel/Realtek "
        "driver. Verify with LatencyMon.",
        url="https://www.resplendence.com/latencymon",
    )
    latency.add(
        Severity.INFO,
        "This is a quick heuristic, not a real latency measurement",
        detail="For an accurate picture, run LatencyMon for a few minutes.",
        url="https://www.resplendence.com/latencymon",
    )
    cats.append(latency)

    registry = CategoryResult(key="registry", label="Registry Configuration", icon="🗄️")
    registry.add(
        Severity.CRITICAL,
        "Service 'Windows Audio' (Audiosrv) is DISABLED",
        detail="A core audio service is set to Disabled. With it off, Windows can't "
        "build audio endpoints — your controller simply won't appear. This is the "
        "tell-tale fingerprint of an optimizer that 'cleaned up' essential services.",
        fix="sc config Audiosrv start= auto\nnet start Audiosrv",
    )
    registry.add(
        Severity.WARNING,
        "Windows Fast Startup is enabled",
        detail="Fast Startup hibernates the kernel instead of fully shutting down, so "
        "USB controllers may not re-enumerate cleanly after a 'shutdown'.",
        fix="Control Panel -> Power Options -> 'Choose what the power buttons do' -> "
        "uncheck 'Turn on fast startup'.",
    )
    cats.append(registry)

    return ScanReport(
        system_info={
            "os": "Microsoft Windows 11 Home",
            "build": "22631",
            "cpu": "AMD Ryzen 7 5800X 8-Core Processor",
            "cpu_logical": 16,
            "ram_total_gb": 32.0,
            "machine": "AMD64",
            "hostname": "DJ-LAPTOP",
            "is_admin": False,
        },
        categories=cats,
        started_at="2026-06-06T21:00:00+00:00",
        finished_at="2026-06-06T21:00:06+00:00",
        app_version=__version__,
    )


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "docs" / "sample-report.html"
    write_html_report(_build(), out)
    print(f"Wrote {out}")
