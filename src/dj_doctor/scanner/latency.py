"""DPC latency quick-check: flag drivers known to cause audio glitches.

This is a *heuristic*, not a measurement. True DPC latency analysis needs ETW
tracing over time — that's what LatencyMon does. DJ Doctor instead looks for the
usual suspects (certain network/WiFi drivers, vendor 'suite' services) and tells
you to confirm with LatencyMon.
"""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge import recommendations
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import PlatformError, ps_json

LABEL = "DPC Latency Indicators"
ICON = "⏱️"

LATENCYMON_URL = "https://www.resplendence.com/latencymon"

# Driver/service name fragments with a reputation for high DPC latency.
# Matched case-insensitively against present device drivers / services.
HIGH_LATENCY_HINTS = {
    "killer": "Killer networking drivers are a frequent high-DPC-latency culprit.",
    "rtwlan": "Some Realtek WiFi drivers (rtwlan*) are known for latency spikes.",
    "athw": "Older Atheros WiFi drivers (athw*) can cause DPC latency.",
    "rt640": "Some Realtek Gigabit NIC drivers can spike DPC latency under load.",
    "ndis": "Network stack (ndis.sys) latency is usually driven by the NIC/WiFi driver.",
    "bcmwl": "Broadcom WiFi drivers (bcmwl*) have caused latency on some laptops.",
    "nvlddmkm": "NVIDIA display driver (nvlddmkm.sys) can spike latency with overlays on.",
    "igdkmd": "Intel integrated GPU driver can contribute to latency in some builds.",
}


def get_net_adapters() -> list[dict[str, Any]]:
    """Return network adapters with driver info (best-effort)."""
    try:
        rows = ps_json(
            "Get-NetAdapter | Select-Object Name, InterfaceDescription, "
            "DriverFileName, DriverVersion, Status",
            depth=2,
        )
    except PlatformError:
        return []
    return [
        {
            "name": r.get("Name", ""),
            "description": r.get("InterfaceDescription", ""),
            "driver_file": r.get("DriverFileName", ""),
            "driver_version": r.get("DriverVersion", ""),
            "status": r.get("Status", ""),
        }
        for r in rows
    ]


def analyze(adapters: list[dict[str, Any]]) -> CategoryResult:
    result = CategoryResult(key="latency", label=LABEL, icon=ICON)
    rec = recommendations.get("high_latency_driver")

    hits = 0
    for ad in adapters:
        haystack = " ".join(
            str(ad.get(k, "")) for k in ("description", "driver_file", "name")
        ).lower()
        for hint, why in HIGH_LATENCY_HINTS.items():
            if hint in haystack:
                hits += 1
                result.add(
                    Severity.WARNING,
                    f"Potential high-latency driver: {ad.get('description') or ad.get('name')}",
                    detail=why + " " + rec["why"],
                    fix=rec["fix"],
                    url=LATENCYMON_URL,
                    evidence={
                        "adapter": ad.get("name"),
                        "driver_file": ad.get("driver_file"),
                        "driver_version": ad.get("driver_version"),
                    },
                )
                break

    if hits == 0:
        result.add(
            Severity.OK,
            "No known high-latency network/GPU drivers detected",
            detail="None of the usual DPC-latency offenders were found by name.",
        )

    # Always include the LatencyMon disclaimer.
    result.add(
        Severity.INFO,
        "This is a quick heuristic, not a real latency measurement",
        detail=(
            "For an accurate picture of DPC/ISR latency over time, run LatencyMon "
            "for a few minutes while idle and while playing audio. If it reports the "
            "system is suitable for real-time audio, you're good."
        ),
        url=LATENCYMON_URL,
    )
    return result


def scan() -> CategoryResult:
    try:
        adapters = get_net_adapters()
    except PlatformError as exc:
        result = CategoryResult(key="latency", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(Severity.SKIPPED, "Could not check latency indicators", detail=str(exc))
        return result
    return analyze(adapters)
