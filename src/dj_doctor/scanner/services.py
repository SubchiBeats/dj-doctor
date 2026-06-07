"""Scan running Windows services for known USB-audio conflicts."""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge.known_conflicts import match_services
from dj_doctor.models import CategoryResult, Severity
from dj_doctor.platform_utils import PlatformError, ps_json

LABEL = "Conflicting Services"
ICON = "🛠️"


def get_services() -> list[dict[str, Any]]:
    """Return all installed services as dicts: name, display_name, state, start_mode."""
    rows = ps_json(
        "Get-CimInstance Win32_Service | "
        "Select-Object Name, DisplayName, State, StartMode, PathName",
        depth=2,
    )
    services = []
    for r in rows:
        services.append(
            {
                "name": r.get("Name", ""),
                "display_name": r.get("DisplayName", ""),
                "state": r.get("State", ""),
                "start_mode": r.get("StartMode", ""),
                "path": r.get("PathName", ""),
            }
        )
    return services


def analyze(services: list[dict[str, Any]]) -> CategoryResult:
    """Pure logic: turn a list of services into findings. Easy to unit-test."""
    result = CategoryResult(key="services", label=LABEL, icon=ICON)
    matches = match_services(services)

    if not matches:
        result.add(
            Severity.OK,
            "No known conflicting services detected",
            detail="None of the services running match DJ Doctor's conflict database.",
        )
        return result

    for match in matches:
        conflict = match["conflict"]
        svc = match["evidence"]
        running = (svc.get("state", "").lower() == "running")

        # A stopped service is much less of a threat — downgrade to INFO.
        if running:
            sev = Severity(conflict["severity"]) if conflict["severity"] in (
                "critical",
                "warning",
                "info",
            ) else Severity.WARNING
        else:
            sev = Severity.INFO

        state = svc.get("state", "Unknown")
        start = svc.get("start_mode", "Unknown")
        name = svc.get("name") or "(unknown)"
        display = svc.get("display_name") or name

        title = f"{conflict['name']}: '{display}' ({name}) — {state}"
        if not running:
            title += f", startup: {start}"

        result.add(
            sev,
            title,
            detail=conflict["description"],
            fix=conflict["fix"],
            url=conflict.get("url", ""),
            evidence={
                "service_name": name,
                "display_name": display,
                "state": state,
                "start_mode": start,
                "conflict_type": conflict["type"],
            },
        )
    return result


def scan() -> CategoryResult:
    try:
        services = get_services()
    except PlatformError as exc:
        result = CategoryResult(key="services", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(
            Severity.SKIPPED,
            "Could not enumerate services",
            detail=str(exc),
        )
        return result
    return analyze(services)
