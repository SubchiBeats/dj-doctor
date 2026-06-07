"""Rich console rendering: banner, per-category findings, and a summary panel."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from dj_doctor import __version__
from dj_doctor.branding import BANNER, TAGLINE
from dj_doctor.models import CategoryResult, ScanReport, Severity

# Visual style for each severity: (symbol, rich style, label).
SEV_STYLE = {
    Severity.CRITICAL: ("✖", "bold white on red", "CRITICAL"),
    Severity.WARNING: ("▲", "bold black on yellow", "WARNING"),
    Severity.INFO: ("ℹ", "bold cyan", "INFO"),
    Severity.OK: ("✔", "bold green", "OK"),
    Severity.SKIPPED: ("·", "dim", "SKIPPED"),
}

SEV_COLOR = {
    Severity.CRITICAL: "red",
    Severity.WARNING: "yellow",
    Severity.INFO: "cyan",
    Severity.OK: "green",
    Severity.SKIPPED: "bright_black",
}


def print_banner(console: Console) -> None:
    art = Text(BANNER, style="bold magenta")
    subtitle = Text(f"  v{__version__}  —  {TAGLINE}", style="bold cyan")
    console.print(art)
    console.print(subtitle)
    console.print(
        Text(
            "  Read-only health check · nothing is changed on your system",
            style="dim",
        )
    )
    console.print()


def _render_finding(console: Console, finding, verbose: bool) -> None:
    symbol, style, label = SEV_STYLE[finding.severity]
    color = SEV_COLOR[finding.severity]

    head = Text()
    head.append(f"  {symbol} ", style=color)
    head.append(f"{label}: ", style=style)
    head.append(finding.title, style=f"bold {color}" if finding.severity.is_problem else color)
    console.print(head)

    # Detail + fix shown for problems always; for OK/INFO only when verbose.
    show_body = finding.severity.is_problem or verbose
    if show_body and finding.detail:
        console.print(Text(f"      → {finding.detail}", style="white"))
    if show_body and finding.fix:
        fix_lines = finding.fix.split("\n")
        console.print(Text(f"      → FIX: {fix_lines[0]}", style="bright_white"))
        for line in fix_lines[1:]:
            console.print(Text(f"        {line}", style="bright_white"))
    if show_body and finding.url:
        console.print(Text(f"      → More: {finding.url}", style="blue underline"))


def _render_category(console: Console, cat: CategoryResult, verbose: bool, quick: bool) -> None:
    header = Text()
    header.append(f"\n{cat.icon}  ", style="bold")
    header.append(cat.label, style="bold magenta")
    if cat.skipped_reason:
        header.append("  (skipped)", style="dim")
    console.print(header)
    console.rule(style="bright_black")

    findings = cat.findings
    if quick:
        findings = [f for f in findings if f.severity.is_problem]
        if not findings:
            console.print(Text("  ✔ No issues", style="green"))
            return

    for finding in findings:
        _render_finding(console, finding, verbose)


def _summary_panel(report: ScanReport) -> Panel:
    counts = report.summary_counts()
    table = Table.grid(padding=(0, 2))
    table.add_column(justify="left")
    table.add_column(justify="right")

    rows = [
        (Severity.CRITICAL, "Critical"),
        (Severity.WARNING, "Warning"),
        (Severity.INFO, "Info"),
        (Severity.OK, "OK"),
    ]
    if counts.get("skipped"):
        rows.append((Severity.SKIPPED, "Skipped"))

    for sev, label in rows:
        symbol, _, _ = SEV_STYLE[sev]
        color = SEV_COLOR[sev]
        n = counts.get(sev.value, 0)
        table.add_row(
            Text(f"{symbol} {label}", style=color),
            Text(str(n), style=f"bold {color}"),
        )

    crit = counts.get("critical", 0)
    warn = counts.get("warning", 0)
    if crit:
        verdict = Text("Not gig-ready — fix the critical items above.", style="bold red")
    elif warn:
        verdict = Text("Mostly fine — review the warnings before your set.", style="bold yellow")
    else:
        verdict = Text("Looking good. Go make them dance. 🎶", style="bold green")

    body = Table.grid()
    body.add_row(table)
    body.add_row(Text(""))
    body.add_row(verdict)
    body.add_row(Text(""))
    body.add_row(
        Text(
            "Export a shareable report:  dj-doctor scan --report html",
            style="dim",
        )
    )

    return Panel(
        body,
        title="[bold]📋 Scan Summary[/bold]",
        border_style="magenta",
        padding=(1, 3),
    )


def render_report(
    report: ScanReport,
    console: Console | None = None,
    verbose: bool = False,
    quick: bool = False,
) -> None:
    console = console or Console()
    for cat in report.categories:
        _render_category(console, cat, verbose=verbose, quick=quick)
    console.print()
    console.print(_summary_panel(report))
