"""Scan running processes for known conflicts and excessive CPU use."""

from __future__ import annotations

from typing import Any

from dj_doctor.knowledge import recommendations
from dj_doctor.knowledge.known_conflicts import match_processes
from dj_doctor.models import CategoryResult, Severity

LABEL = "Conflicting Processes"
ICON = "📊"

# A single process pinning this fraction of total CPU is worth flagging.
HIGH_CPU_PERCENT = 25.0

# Pseudo-processes whose "CPU" is really idle/kernel accounting — never flag.
CPU_HOG_IGNORE = {"system idle process", "idle", "system"}


def get_processes(sample: bool = True) -> list[dict[str, Any]]:
    """Return running processes with name, pid, and (optionally) cpu_percent.

    ``cpu_percent`` requires a short sampling window; pass ``sample=False`` to
    skip it (used by tests that inject their own data).
    """
    import psutil

    procs: dict[int, dict[str, Any]] = {}
    for p in psutil.process_iter(["pid", "name"]):
        try:
            procs[p.pid] = {"pid": p.pid, "name": p.info.get("name") or "", "cpu": 0.0}
            if sample:
                p.cpu_percent(None)  # prime the per-process counter
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if sample:
        # Let the counters accumulate, then read the delta.
        psutil.cpu_percent(None)
        import time

        time.sleep(0.4)
        ncpu = psutil.cpu_count() or 1
        for p in psutil.process_iter(["pid"]):
            try:
                if p.pid in procs:
                    # Normalise to total-system percentage.
                    procs[p.pid]["cpu"] = round(p.cpu_percent(None) / ncpu, 1)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

    return list(procs.values())


def analyze(processes: list[dict[str, Any]]) -> CategoryResult:
    result = CategoryResult(key="processes", label=LABEL, icon=ICON)

    matches = match_processes(processes)
    for match in matches:
        conflict = match["conflict"]
        proc = match["evidence"]
        sev = (
            Severity(conflict["severity"])
            if conflict["severity"] in ("critical", "warning", "info")
            else Severity.WARNING
        )
        result.add(
            sev,
            f"{conflict['name']}: '{proc.get('name')}' is running",
            detail=conflict["description"],
            fix=conflict["fix"],
            url=conflict.get("url", ""),
            evidence={"process": proc.get("name"), "pid": proc.get("pid")},
        )

    # Flag any single process hogging CPU (likely to cause dropouts). Skip the
    # System Idle Process — its "CPU%" is the share of the CPU doing *nothing*.
    hoggers = sorted(
        (
            p
            for p in processes
            if p.get("cpu", 0.0) >= HIGH_CPU_PERCENT
            and (p.get("name") or "").lower() not in CPU_HOG_IGNORE
            and p.get("pid", -1) not in (0, 4)
        ),
        key=lambda p: p.get("cpu", 0.0),
        reverse=True,
    )
    rec = recommendations.get("high_cpu_process")
    for p in hoggers[:5]:
        result.add(
            Severity.WARNING,
            f"High CPU usage: '{p.get('name')}' at ~{p.get('cpu')}% of total CPU",
            detail=rec["why"],
            fix=rec["fix"],
            evidence={"process": p.get("name"), "pid": p.get("pid"), "cpu": p.get("cpu")},
        )

    if not result.findings:
        result.add(
            Severity.OK,
            "No known conflicting or CPU-hogging processes detected",
            detail="Running processes look clean for a DJ session.",
        )
    return result


def scan() -> CategoryResult:
    try:
        import psutil  # noqa: F401
    except Exception as exc:  # pragma: no cover - psutil always installed
        result = CategoryResult(key="processes", label=LABEL, icon=ICON)
        result.skipped_reason = f"psutil unavailable: {exc}"
        result.add(Severity.SKIPPED, "Could not enumerate processes", detail=str(exc))
        return result

    try:
        processes = get_processes(sample=True)
    except Exception as exc:
        result = CategoryResult(key="processes", label=LABEL, icon=ICON)
        result.skipped_reason = str(exc)
        result.add(Severity.SKIPPED, "Could not enumerate processes", detail=str(exc))
        return result
    return analyze(processes)
