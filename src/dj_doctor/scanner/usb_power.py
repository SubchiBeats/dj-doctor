"""USB power management: per-hub 'turn off to save power' + controller types."""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge import recommendations
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import PlatformError, ps_json

LABEL = "USB Power Management"
ICON = "🔌"


def get_usb_hubs() -> list[dict[str, Any]]:
    """Return USB hub / controller devices with friendly name and instance id."""
    rows = ps_json(
        "Get-PnpDevice -PresentOnly -Class USB | "
        "Select-Object FriendlyName, InstanceId, Status",
        depth=2,
    )
    return [
        {
            "name": r.get("FriendlyName") or "(USB device)",
            "instance_id": r.get("InstanceId", ""),
            "status": r.get("Status", ""),
        }
        for r in rows
    ]


def get_power_management() -> list[dict[str, Any]]:
    """Return MSPower_DeviceEnable entries (Enable=True => allowed to power off).

    This is the WMI backing for the Device Manager checkbox "Allow the computer
    to turn off this device to save power".
    """
    rows = ps_json(
        "Get-CimInstance -Namespace root/wmi -ClassName MSPower_DeviceEnable | "
        "Select-Object InstanceName, Enable",
        depth=2,
    )
    return [
        {"instance_name": r.get("InstanceName", ""), "enable": bool(r.get("Enable"))}
        for r in rows
    ]


def analyze(
    hubs: list[dict[str, Any]], power_mgmt: list[dict[str, Any]]
) -> CategoryResult:
    result = CategoryResult(key="usbpower", label=LABEL, icon=ICON)

    # Hubs / root hubs with power management ENABLED are the danger.
    hub_power_entries = [
        e
        for e in power_mgmt
        if e["enable"] and "usb" in e["instance_name"].lower()
    ]
    rec = recommendations.get("usb_hub_power_management")

    # Identify hubs specifically (root hubs / generic hubs) for clearer messaging.
    hub_instances = {
        h["instance_id"].lower(): h["name"]
        for h in hubs
        if "root_hub" in h["instance_id"].lower()
        or "roothub" in h["instance_id"].lower()
        or "hub" in (h["name"] or "").lower()
    }

    flagged_names: list[str] = []
    for entry in hub_power_entries:
        inst = entry["instance_name"].lower()
        # Map WMI instance back to a friendly hub name where possible.
        friendly = next(
            (name for key, name in hub_instances.items() if key.split("\\")[-1][:8] in inst),
            None,
        )
        is_hub = friendly is not None or "hub" in inst
        if not is_hub:
            continue
        flagged_names.append(friendly or entry["instance_name"])

    if flagged_names:
        # Several hubs often share the same friendly name ("Generic USB Hub").
        # Aggregate identical names into one finding with a count, so the report
        # reads cleanly instead of repeating the same line.
        from collections import Counter

        for name, n in Counter(flagged_names).items():
            suffix = f"  (×{n} hubs)" if n > 1 else ""
            result.add(
                Severity.CRITICAL,
                f"USB hub power management ENABLED: {name}{suffix}",
                detail=rec["why"],
                fix=rec["fix"],
                evidence={"hub": name, "count": n},
            )
    elif hub_power_entries:
        # We saw power-managed USB endpoints but couldn't pin them to hubs.
        result.add(
            Severity.WARNING,
            f"{len(hub_power_entries)} USB device(s) allow Windows to power them down",
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"count": len(hub_power_entries)},
        )
    elif not hub_power_entries:
        result.add(
            Severity.OK,
            "No USB hubs are set to power down to save power",
            detail="Your hubs won't cut power to a connected controller.",
        )

    # USB controller type note (xHCI vs eHCI).
    xhci = [h for h in hubs if any(
        k in (h["name"] or "").lower() for k in ("xhci", "extensible", "usb 3", "3.0", "3.1", "3.2")
    )]
    ehci = [h for h in hubs if any(
        k in (h["name"] or "").lower() for k in ("ehci", "enhanced", "usb 2")
    )]
    if xhci or ehci:
        msg = []
        if xhci:
            msg.append(f"{len(xhci)} xHCI (USB 3.x)")
        if ehci:
            msg.append(f"{len(ehci)} eHCI (USB 2.0)")
        result.add(
            Severity.INFO,
            "USB controllers present: " + ", ".join(msg),
            detail=(
                "Some older DJ controllers are happiest on a USB 2.0 (eHCI) port. If "
                "a device misbehaves on a USB 3 port, try a USB 2 port (often the "
                "black ones, or via a powered USB 2 hub)."
            ),
        )

    return result


def scan() -> CategoryResult:
    try:
        hubs = get_usb_hubs()
    except PlatformError as exc:
        result = CategoryResult(key="usbpower", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(Severity.SKIPPED, "Could not read USB power settings", detail=str(exc))
        return result

    try:
        power_mgmt = get_power_management()
    except PlatformError:
        # WMI power class may be unavailable; still report controller types.
        power_mgmt = []
    return analyze(hubs, power_mgmt)
