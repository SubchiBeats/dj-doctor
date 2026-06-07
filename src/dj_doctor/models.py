"""Core data models shared across scanners and reporters.

Every scanner returns a :class:`CategoryResult` made of :class:`Finding` objects.
Keeping this contract tiny and serializable is what lets the console, JSON and
HTML reporters all share one code path.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """Ordered by how loudly DJ Doctor should shout about it."""

    CRITICAL = "critical"  # will definitely cause problems
    WARNING = "warning"    # may cause problems
    INFO = "info"          # informational / context
    OK = "ok"              # checked, looks good
    SKIPPED = "skipped"    # couldn't check (e.g. no admin, not Windows)

    @property
    def rank(self) -> int:
        order = {
            Severity.CRITICAL: 0,
            Severity.WARNING: 1,
            Severity.INFO: 2,
            Severity.OK: 3,
            Severity.SKIPPED: 4,
        }
        return order[self]

    @property
    def is_problem(self) -> bool:
        return self in (Severity.CRITICAL, Severity.WARNING)


@dataclass
class Finding:
    """A single thing DJ Doctor noticed while scanning."""

    severity: Severity
    title: str                 # what was found (one line)
    detail: str = ""           # why it matters, plain English
    fix: str = ""              # how to fix it (command or steps)
    url: str = ""              # optional reference link
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity.value,
            "title": self.title,
            "detail": self.detail,
            "fix": self.fix,
            "url": self.url,
            "evidence": self.evidence,
        }


@dataclass
class CategoryResult:
    """All findings produced by one scanner module."""

    key: str                   # stable id, e.g. "services"
    label: str                 # human title, e.g. "Conflicting Services"
    icon: str = "*"            # emoji used in HTML / rich header
    findings: list[Finding] = field(default_factory=list)
    skipped_reason: str = ""   # set when the whole category couldn't run

    def add(self, severity: Severity, title: str, **kw: Any) -> Finding:
        finding = Finding(severity=severity, title=title, **kw)
        self.findings.append(finding)
        return finding

    @property
    def worst(self) -> Severity:
        if not self.findings:
            return Severity.SKIPPED if self.skipped_reason else Severity.OK
        return min((f.severity for f in self.findings), key=lambda s: s.rank)

    def counts(self) -> dict[str, int]:
        c = {s.value: 0 for s in Severity}
        for f in self.findings:
            c[f.severity.value] += 1
        return c

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "icon": self.icon,
            "skipped_reason": self.skipped_reason,
            "findings": [f.to_dict() for f in self.findings],
            "counts": self.counts(),
        }


@dataclass
class ScanReport:
    """The full output of a scan: system info + every category + a summary."""

    system_info: dict[str, Any]
    categories: list[CategoryResult]
    started_at: str = ""
    finished_at: str = ""
    app_version: str = ""

    def summary_counts(self) -> dict[str, int]:
        total = {s.value: 0 for s in Severity}
        for cat in self.categories:
            for sev, n in cat.counts().items():
                total[sev] += n
        return total

    def to_dict(self) -> dict[str, Any]:
        return {
            "app": "DJ Doctor",
            "app_version": self.app_version,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "system_info": self.system_info,
            "summary": self.summary_counts(),
            "categories": [c.to_dict() for c in self.categories],
        }
