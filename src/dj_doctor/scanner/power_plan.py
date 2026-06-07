"""Analyze the active Windows power plan for settings that hurt audio."""

from __future__ import annotations

import re

from dj_doctor.knowledge import recommendations
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import PlatformError, run_command

LABEL = "Power Configuration"
ICON = "🔋"

# Subgroup / setting GUIDs used by powercfg.
SUB_USB = "2a737441-1930-4402-8d77-b2bebba308a3"
SET_USB_SELECTIVE_SUSPEND = "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"
SUB_PROCESSOR = "54533251-82be-4824-96c1-47b60b740d00"
SET_PROC_MIN_STATE = "893dee8e-2bef-41e0-89c6-b55d0929964c"
SUB_PCIE = "501a4d13-42af-4429-9fd1-a8218c268e20"
SET_PCIE_ASPM = "ee12f906-d277-404b-b6da-e5fa1a576df5"

_GUID_NAME_RE = re.compile(
    r"Power Scheme GUID:\s*([0-9a-fA-F-]+)\s*\(([^)]+)\)"
)
_AC_INDEX_RE = re.compile(r"Current AC Power Setting Index:\s*(0x[0-9a-fA-F]+)")


def get_active_scheme() -> tuple[str, str]:
    """Return (guid, friendly_name) of the active power plan."""
    out = run_command(["powercfg", "/getactivescheme"])
    m = _GUID_NAME_RE.search(out)
    if not m:
        raise PlatformError("Could not parse active power scheme.")
    return m.group(1), m.group(2).strip()


def query_setting(subgroup: str, setting: str) -> int | None:
    """Return the active-plan AC value for a powercfg setting, or None."""
    try:
        out = run_command(
            ["powercfg", "/query", "SCHEME_CURRENT", subgroup, setting]
        )
    except PlatformError:
        return None
    m = _AC_INDEX_RE.search(out)
    if not m:
        return None
    return int(m.group(1), 16)


def analyze(
    scheme_name: str,
    usb_suspend: int | None,
    proc_min: int | None,
    pcie_aspm: int | None,
) -> CategoryResult:
    result = CategoryResult(key="power", label=LABEL, icon=ICON)

    # Active plan.
    name_l = scheme_name.lower()
    if "high performance" in name_l or "ultimate" in name_l:
        result.add(
            Severity.OK,
            f"Active power plan is '{scheme_name}'",
            detail="Good choice for stable, low-latency audio.",
        )
    else:
        rec = recommendations.get("power_plan_not_performance")
        result.add(
            Severity.WARNING,
            f"Active power plan is '{scheme_name}'",
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"plan": scheme_name},
        )

    # USB selective suspend (within the power plan).
    if usb_suspend is None:
        result.add(
            Severity.INFO,
            "Could not read USB selective suspend setting",
            detail="The power plan may not expose this setting on this system.",
        )
    elif usb_suspend == 0:
        result.add(
            Severity.OK,
            "USB selective suspend is disabled",
            detail="Windows won't power down USB ports — good for controllers.",
        )
    else:
        rec = recommendations.get("usb_selective_suspend")
        result.add(
            Severity.CRITICAL,
            "USB selective suspend is ENABLED",
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"ac_value": usb_suspend},
        )

    # Minimum processor state.
    if proc_min is not None:
        if proc_min < 50:
            rec = recommendations.get("processor_min_state_low")
            result.add(
                Severity.WARNING,
                f"Minimum processor state is {proc_min}%",
                detail=rec["why"],
                fix=rec["fix"],
                evidence={"min_processor_state": proc_min},
            )
        else:
            result.add(
                Severity.OK,
                f"Minimum processor state is {proc_min}%",
                detail="High enough to avoid latency from deep CPU idle ramps.",
            )

    # PCIe ASPM.
    if pcie_aspm is not None:
        if pcie_aspm != 0:
            rec = recommendations.get("pcie_aspm_enabled")
            result.add(
                Severity.WARNING,
                "PCI Express link state power management is enabled",
                detail=rec["why"],
                fix=rec["fix"],
                evidence={"aspm_value": pcie_aspm},
            )
        else:
            result.add(
                Severity.OK,
                "PCI Express link state power management is off",
                detail="PCIe links to USB controllers stay awake.",
            )

    return result


def scan() -> CategoryResult:
    try:
        _, scheme_name = get_active_scheme()
    except PlatformError as exc:
        result = CategoryResult(key="power", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(Severity.SKIPPED, "Could not read power configuration", detail=str(exc))
        return result

    usb_suspend = query_setting(SUB_USB, SET_USB_SELECTIVE_SUSPEND)
    proc_min = query_setting(SUB_PROCESSOR, SET_PROC_MIN_STATE)
    pcie_aspm = query_setting(SUB_PCIE, SET_PCIE_ASPM)
    return analyze(scheme_name, usb_suspend, proc_min, pcie_aspm)
