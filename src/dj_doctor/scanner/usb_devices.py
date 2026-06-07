"""Enumerate connected USB audio devices and flag any in a bad state."""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge import recommendations
from dj_doctor.knowledge.known_devices import find_device, parse_vid_pid
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import PlatformError, ps_json

LABEL = "USB Audio Devices"
ICON = "🎛️"

# Device Manager classes that hold USB audio / DJ controller endpoints.
AUDIO_CLASSES = {"media", "audioendpoint", "softwaredevice"}
# Service names that indicate the Windows USB Audio class driver is in use.
GENERIC_AUDIO_SERVICES = {"usbaudio", "usbaudio2"}


def get_usb_devices() -> list[dict[str, Any]]:
    """Return present USB devices with status, class, service and driver version."""
    script = (
        "Get-PnpDevice -PresentOnly | "
        "Where-Object { $_.InstanceId -like 'USB\\*' } | "
        "ForEach-Object { "
        "$dv = ($_ | Get-PnpDeviceProperty -KeyName 'DEVPKEY_Device_DriverVersion' "
        "-ErrorAction SilentlyContinue).Data; "
        "[PSCustomObject]@{ "
        "FriendlyName=$_.FriendlyName; InstanceId=$_.InstanceId; Class=$_.Class; "
        "Status=$_.Status; Problem=$_.Problem; Service=$_.Service; "
        "Manufacturer=$_.Manufacturer; DriverVersion=$dv } }"
    )
    rows = ps_json(script, depth=4, timeout=45)
    devices = []
    for r in rows:
        devices.append(
            {
                "name": r.get("FriendlyName") or "(unnamed USB device)",
                "instance_id": r.get("InstanceId", ""),
                "class": r.get("Class", ""),
                "status": r.get("Status", ""),
                "problem": r.get("Problem", ""),
                "service": r.get("Service", ""),
                "manufacturer": r.get("Manufacturer", ""),
                "driver_version": r.get("DriverVersion", ""),
            }
        )
    return devices


def is_audio_device(dev: dict[str, Any]) -> bool:
    """Decide whether a USB device is part of an audio path worth reporting."""
    cls = (dev.get("class") or "").lower()
    if cls in AUDIO_CLASSES:
        return True
    if (dev.get("service") or "").lower() in GENERIC_AUDIO_SERVICES:
        return True
    # Match against the known-device database by name or hardware id.
    if find_device(dev.get("name", ""), dev.get("instance_id", "")):
        return True
    # Fallback name heuristics. Deliberately specific to audio gear — a bare
    # "controller" would wrongly catch Xbox/game controllers, so we don't use it;
    # real DJ controllers are class-compliant (MEDIA class / usbaudio service) or
    # listed in the device database, both handled above.
    name = (dev.get("name") or "").lower()
    audio_keywords = (
        "audio",
        "ddj",
        "traktor",
        "rekordbox",
        "serato",
        "mixer",
        "soundcard",
        "sound card",
        "interface",
        "dj control",
        "djcontrol",
    )
    return any(k in name for k in audio_keywords)


def analyze(devices: list[dict[str, Any]]) -> CategoryResult:
    result = CategoryResult(key="usb", label=LABEL, icon=ICON)
    audio_devices = [d for d in devices if is_audio_device(d)]

    if not audio_devices:
        result.add(
            Severity.INFO,
            "No USB audio devices detected",
            detail=(
                "DJ Doctor didn't find a connected USB audio device. If your "
                "controller/interface is plugged in, this itself is the problem — "
                "check the cable/port and the Services and Registry sections below."
            ),
            fix=(
                "Plug the device into a USB port directly on the computer (not a "
                "passive hub), then run 'pnputil /scan-devices' in an admin terminal "
                "and re-run DJ Doctor."
            ),
        )
        return result

    rec_error = recommendations.get("device_error_state")
    for dev in audio_devices:
        vidpid = parse_vid_pid(dev.get("instance_id", ""))
        vidpid_str = f"VID_{vidpid[0]}&PID_{vidpid[1]}" if vidpid else "unknown id"
        known = find_device(dev.get("name", ""), dev.get("instance_id", ""))
        status = (dev.get("status") or "").upper()

        evidence = {
            "name": dev.get("name"),
            "vid_pid": vidpid_str,
            "class": dev.get("class"),
            "status": dev.get("status"),
            "service": dev.get("service"),
            "driver_version": dev.get("driver_version"),
        }

        if status and status != "OK":
            result.add(
                Severity.CRITICAL,
                f"{dev.get('name')} [{vidpid_str}] — status: {status}",
                detail=(
                    "This audio device is present but not working (error or disabled "
                    "state), so your DJ software cannot use it."
                ),
                fix=rec_error["fix"],
                evidence=evidence,
            )
        else:
            result.add(
                Severity.OK,
                f"{dev.get('name')} [{vidpid_str}] — connected, status: OK",
                detail=(
                    f"Driver version {dev.get('driver_version') or 'n/a'}, "
                    f"service '{dev.get('service') or 'n/a'}'."
                ),
                evidence=evidence,
            )

        # Add a device-specific note from the knowledge base.
        if known:
            note = known["notes"]
            issues = ", ".join(known.get("common_issues", []))
            detail = note + (f" Common issues: {issues}." if issues else "")
            result.add(
                Severity.INFO,
                f"Known device: {known['name']} ({known['brand']}) — "
                f"{known['driver_type']} driver",
                detail=detail,
                evidence={"matched": known["name"], "driver_type": known["driver_type"]},
            )

    return result


def scan() -> CategoryResult:
    try:
        devices = get_usb_devices()
    except PlatformError as exc:
        result = CategoryResult(key="usb", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(
            Severity.SKIPPED,
            "Could not enumerate USB devices",
            detail=str(exc),
        )
        return result
    return analyze(devices)
