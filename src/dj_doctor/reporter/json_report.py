"""Export a scan as JSON for archiving, diffing, or feeding other tools."""

from __future__ import annotations

import json
from pathlib import Path

from dj_doctor.models import ScanReport


def report_to_json(report: ScanReport, indent: int = 2) -> str:
    return json.dumps(report.to_dict(), indent=indent, ensure_ascii=False)


def write_json_report(report: ScanReport, path: str | Path) -> Path:
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_to_json(report), encoding="utf-8")
    return path
