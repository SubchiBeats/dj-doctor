"""Registry checks for configs that break USB audio (read-only)."""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge import recommendations
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import IS_WINDOWS

LABEL = "Registry Configuration"
ICON = "🗄️"

# Windows service "Start" values.
START_NAMES = {0: "boot", 1: "system", 2: "automatic", 3: "manual", 4: "disabled"}

# Core services whose Start type DJ Doctor cares about, with how bad it is if
# they're disabled.
CRITICAL_SERVICES = {
    "Audiosrv": ("Windows Audio", Severity.CRITICAL),
    "AudioEndpointBuilder": ("Windows Audio Endpoint Builder", Severity.CRITICAL),
    "PlugPlay": ("Plug and Play", Severity.CRITICAL),
    "usbaudio": ("USB Audio class driver", Severity.CRITICAL),
    "usbaudio2": ("USB Audio 2.0 class driver", Severity.WARNING),
    "hidserv": ("Human Interface Device Service", Severity.WARNING),
}

USB_CLASS_GUID = "{36FC9E60-C465-11CF-8056-444553540000}"


def _read_service_start(name: str) -> int | None:
    """Return the Start value for a service, or None if unreadable/missing."""
    if not IS_WINDOWS:
        return None
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            rf"SYSTEM\CurrentControlSet\Services\{name}",
        ) as key:
            return int(winreg.QueryValueEx(key, "Start")[0])
    except FileNotFoundError:
        return None
    except OSError:
        raise


def _read_hiberboot() -> int | None:
    if not IS_WINDOWS:
        return None
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
        ) as key:
            return int(winreg.QueryValueEx(key, "HiberbootEnabled")[0])
    except FileNotFoundError:
        return None


def _read_usb_class_filters() -> dict[str, list[str]]:
    if not IS_WINDOWS:
        return {}
    import winreg

    filters: dict[str, list[str]] = {}
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            rf"SYSTEM\CurrentControlSet\Control\Class\{USB_CLASS_GUID}",
        ) as key:
            for value_name in ("UpperFilters", "LowerFilters"):
                try:
                    val = winreg.QueryValueEx(key, value_name)[0]
                    if val:
                        filters[value_name] = list(val)
                except FileNotFoundError:
                    continue
    except FileNotFoundError:
        return {}
    return filters


def gather() -> dict[str, Any]:
    """Read all registry values of interest. Individual misses become None."""
    data: dict[str, Any] = {"services": {}, "errors": {}}
    for svc in list(CRITICAL_SERVICES) + ["USBSTOR"]:
        try:
            data["services"][svc] = _read_service_start(svc)
        except OSError as exc:
            data["services"][svc] = None
            data["errors"][svc] = str(exc)
    try:
        data["hiberboot"] = _read_hiberboot()
    except OSError as exc:
        data["hiberboot"] = None
        data["errors"]["hiberboot"] = str(exc)
    try:
        data["usb_class_filters"] = _read_usb_class_filters()
    except OSError as exc:
        data["usb_class_filters"] = {}
        data["errors"]["usb_class_filters"] = str(exc)
    return data


def analyze(data: dict[str, Any]) -> CategoryResult:
    result = CategoryResult(key="registry", label=LABEL, icon=ICON)
    services = data.get("services", {})

    # Core audio / PnP services.
    rec_disabled = recommendations.get("audio_service_disabled")
    rec_usbaudio = recommendations.get("usb_audio_class_disabled")
    any_service_finding = False
    for svc, (friendly, sev) in CRITICAL_SERVICES.items():
        start = services.get(svc)
        if start is None:
            continue  # not present or unreadable; skip quietly
        if start == 4:  # disabled
            any_service_finding = True
            rec = rec_usbaudio if svc.startswith("usbaudio") else rec_disabled
            result.add(
                sev,
                f"Service '{friendly}' ({svc}) is DISABLED",
                detail=rec["why"],
                fix=rec["fix"],
                evidence={"service": svc, "start": START_NAMES.get(start, start)},
            )

    if not any_service_finding and services:
        present = [s for s in CRITICAL_SERVICES if services.get(s) is not None]
        result.add(
            Severity.OK,
            "Core audio & Plug-and-Play services are enabled",
            detail="Checked: " + ", ".join(present) + ". None are disabled.",
        )

    # USBSTOR (USB mass storage) — not audio, but a tampering signal.
    usbstor = services.get("USBSTOR")
    if usbstor == 4:
        rec = recommendations.get("usbstor_disabled")
        result.add(
            Severity.INFO,
            "USB storage (USBSTOR) is disabled",
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"start": "disabled"},
        )

    # Fast Startup.
    hiberboot = data.get("hiberboot")
    if hiberboot == 1:
        rec = recommendations.get("fast_startup_enabled")
        result.add(
            Severity.WARNING,
            "Windows Fast Startup is enabled",
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"HiberbootEnabled": 1},
        )
    elif hiberboot == 0:
        result.add(
            Severity.OK,
            "Windows Fast Startup is disabled",
            detail="USB controllers will re-enumerate cleanly on shutdown/boot.",
        )

    # USB class upper/lower filters (third-party USB filter drivers).
    filters = data.get("usb_class_filters") or {}
    if filters:
        flat = [f for vals in filters.values() for f in vals]
        result.add(
            Severity.INFO,
            "Third-party USB class filter driver(s) present: " + ", ".join(flat),
            detail=(
                "Filter drivers sit in the USB stack and can occasionally interfere "
                "with device behaviour. These are often from VPNs, security tools, or "
                "virtualization software. Usually fine — noted for awareness."
            ),
            evidence=filters,
        )

    if not result.findings:
        result.add(
            Severity.INFO,
            "Registry checks completed",
            detail="No registry-level problems found (some keys may need admin to read).",
        )
    return result


def scan() -> CategoryResult:
    if not IS_WINDOWS:
        result = CategoryResult(key="registry", label=LABEL, icon=ICON)
        result.skipped_reason = "Registry checks are Windows-only."
        result.add(
            Severity.SKIPPED,
            "Registry checks skipped",
            detail="Not running on Windows.",
        )
        return result
    try:
        data = gather()
    except Exception as exc:  # pragma: no cover - defensive
        result = CategoryResult(key="registry", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(Severity.SKIPPED, "Could not read registry", detail=str(exc))
        return result
    return analyze(data)
