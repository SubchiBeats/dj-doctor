"""Scanner registry + the engine that runs a scan and builds a ScanReport.

Each scanner module exposes a ``scan() -> CategoryResult`` function and ``LABEL``
/ ``ICON`` constants. They're registered here in display order. Adding a new
scan module is a two-line change: write ``mymodule.scan()`` and add it below.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime, timezone

from dj_doctor import __version__
from dj_doctor.models import CategoryResult, ScanReport
from dj_doctor.platform_utils import get_system_info
from dj_doctor.scanner import (
    drivers,
    latency,
    power_plan,
    processes,
    registry,
    services,
    usb_devices,
    usb_power,
)

# Ordered to match the natural "what would a DJ check first" flow.
SCANNERS: dict[str, Callable[[], CategoryResult]] = {
    "usb": usb_devices.scan,
    "drivers": drivers.scan,
    "services": services.scan,
    "processes": processes.scan,
    "power": power_plan.scan,
    "usbpower": usb_power.scan,
    "latency": latency.scan,
    "registry": registry.scan,
}

CATEGORY_KEYS = list(SCANNERS.keys())


def run_scan(
    only: Iterable[str] | None = None,
    progress: Callable[[str, str], None] | None = None,
) -> ScanReport:
    """Run the selected scanners and assemble a :class:`ScanReport`.

    ``only`` restricts to a subset of category keys (default: all).
    ``progress`` is an optional callback ``(key, label)`` invoked before each
    scanner runs, so the CLI can show a spinner.
    """
    selected = list(only) if only else CATEGORY_KEYS
    selected = [k for k in CATEGORY_KEYS if k in selected]  # keep canonical order

    started = datetime.now(timezone.utc)
    categories: list[CategoryResult] = []
    for key in selected:
        scan_fn = SCANNERS[key]
        if progress:
            # Pull the label from the module for a friendly message.
            label = getattr(_module_for(key), "LABEL", key.title())
            progress(key, label)
        try:
            categories.append(scan_fn())
        except Exception as exc:  # last-resort guard: one module can't kill the scan
            cat = CategoryResult(key=key, label=key.title())
            cat.skipped_reason = f"Unexpected error: {exc}"
            from dj_doctor.models import Severity

            cat.add(Severity.SKIPPED, "Scanner crashed", detail=str(exc))
            categories.append(cat)
    finished = datetime.now(timezone.utc)

    return ScanReport(
        system_info=get_system_info(),
        categories=categories,
        started_at=started.isoformat(timespec="seconds"),
        finished_at=finished.isoformat(timespec="seconds"),
        app_version=__version__,
    )


_MODULES = {
    "usb": usb_devices,
    "drivers": drivers,
    "services": services,
    "processes": processes,
    "power": power_plan,
    "usbpower": usb_power,
    "latency": latency,
    "registry": registry,
}


def _module_for(key: str):
    return _MODULES[key]


__all__ = ["SCANNERS", "CATEGORY_KEYS", "run_scan"]
