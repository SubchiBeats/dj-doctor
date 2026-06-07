"""Driver health: right driver for the device, and conflicting ASIO stacks."""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge import recommendations
from dj_doctor.knowledge.known_devices import (
    DRIVER_MANUFACTURER,
    find_device,
)
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import IS_WINDOWS, PlatformError
from dj_doctor.scanner.usb_devices import (
    GENERIC_AUDIO_SERVICES,
    get_usb_devices,
    is_audio_device,
)

LABEL = "Driver Health"
ICON = "🧩"


def get_asio_drivers() -> list[str]:
    """List installed ASIO drivers from the registry (read-only). Empty if none."""
    if not IS_WINDOWS:
        return []
    import winreg

    drivers: list[str] = []
    for root in (winreg.HKEY_LOCAL_MACHINE,):
        try:
            with winreg.OpenKey(root, r"SOFTWARE\ASIO") as key:
                i = 0
                while True:
                    try:
                        drivers.append(winreg.EnumKey(key, i))
                        i += 1
                    except OSError:
                        break
        except FileNotFoundError:
            pass
        # Also check WOW6432Node for 32-bit ASIO drivers on 64-bit Windows.
        try:
            with winreg.OpenKey(root, r"SOFTWARE\WOW6432Node\ASIO") as key:
                i = 0
                while True:
                    try:
                        name = winreg.EnumKey(key, i)
                        if name not in drivers:
                            drivers.append(name)
                        i += 1
                    except OSError:
                        break
        except FileNotFoundError:
            pass
    return drivers


def analyze(devices: list[dict[str, Any]], asio_drivers: list[str]) -> CategoryResult:
    result = CategoryResult(key="drivers", label=LABEL, icon=ICON)
    audio_devices = [d for d in devices if is_audio_device(d)]

    rec_missing = recommendations.get("device_missing_manufacturer_driver")
    for dev in audio_devices:
        known = find_device(dev.get("name", ""), dev.get("instance_id", ""))
        service = (dev.get("service") or "").lower()
        on_generic = service in GENERIC_AUDIO_SERVICES

        if known and known["driver_type"] == DRIVER_MANUFACTURER and on_generic:
            result.add(
                Severity.WARNING,
                f"{known['name']} is using the generic Windows audio driver",
                detail=rec_missing["why"],
                fix=rec_missing["fix"],
                evidence={"device": known["name"], "service": dev.get("service")},
            )
        elif known and on_generic:
            result.add(
                Severity.OK,
                f"{known['name']} is using the generic USB audio class driver "
                "(correct for this device)",
                detail="Class-compliant — no manufacturer driver required.",
                evidence={"device": known["name"], "service": dev.get("service")},
            )
        elif dev.get("service"):
            result.add(
                Severity.INFO,
                f"{dev.get('name')} — driver service '{dev.get('service')}', "
                f"version {dev.get('driver_version') or 'n/a'}",
                detail="Driver in use for this audio device.",
                evidence={"device": dev.get("name"), "service": dev.get("service")},
            )

    # ASIO stacking check.
    asio_lower = [d.lower() for d in asio_drivers]
    has_asio4all = any("asio4all" in d for d in asio_lower)
    native = [d for d in asio_drivers if "asio4all" not in d.lower()]
    if has_asio4all and native:
        rec = recommendations.get("multiple_asio_drivers")
        result.add(
            Severity.WARNING,
            "ASIO4ALL is installed alongside native ASIO driver(s): "
            + ", ".join(native),
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"asio_drivers": asio_drivers},
        )
    elif asio_drivers:
        result.add(
            Severity.INFO,
            f"Installed ASIO driver(s): {', '.join(asio_drivers)}",
            detail="These are the low-latency audio drivers your DAW/DJ apps can use.",
            evidence={"asio_drivers": asio_drivers},
        )

    if not result.findings:
        result.add(
            Severity.OK,
            "No driver problems detected",
            detail="No connected audio device is on the wrong driver, and no "
            "conflicting ASIO stack was found.",
        )
    return result


def scan() -> CategoryResult:
    try:
        devices = get_usb_devices()
    except PlatformError as exc:
        result = CategoryResult(key="drivers", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(Severity.SKIPPED, "Could not read device drivers", detail=str(exc))
        return result

    try:
        asio = get_asio_drivers()
    except Exception:
        asio = []
    return analyze(devices, asio)
