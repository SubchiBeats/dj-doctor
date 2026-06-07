"""DJ Doctor command-line interface (click)."""

from __future__ import annotations

import sys
from pathlib import Path

# On Windows, the console codepage is often cp1252, which can't encode the emoji
# DJ Doctor uses. Reconfigure stdout/stderr to UTF-8 (replacing anything the
# terminal still can't show) so output degrades gracefully instead of crashing.
if sys.platform == "win32":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass

import click
from rich.console import Console
from rich.table import Table

from dj_doctor import __version__
from dj_doctor.knowledge.known_conflicts import KNOWN_CONFLICTS
from dj_doctor.knowledge.known_devices import KNOWN_DEVICES, find_device
from dj_doctor.platform_utils import IS_WINDOWS, is_admin
from dj_doctor.reporter import (
    print_banner,
    render_report,
    write_html_report,
    write_json_report,
)
from dj_doctor.scanner import CATEGORY_KEYS, run_scan

console = Console()

# Friendly aliases the user might type for --only.
ONLY_ALIASES = {
    "usb": "usb",
    "devices": "usb",
    "driver": "drivers",
    "drivers": "drivers",
    "service": "services",
    "services": "services",
    "process": "processes",
    "processes": "processes",
    "power": "power",
    "usbpower": "usbpower",
    "usb-power": "usbpower",
    "latency": "latency",
    "dpc": "latency",
    "registry": "registry",
    "reg": "registry",
}


@click.group(
    context_settings={"help_option_names": ["-h", "--help"]},
    invoke_without_command=True,
)
@click.version_option(__version__, "-V", "--version", prog_name="DJ Doctor")
@click.pass_context
def cli(ctx: click.Context) -> None:
    """🎧 DJ Doctor — USB Audio Conflict Diagnostics for Windows.

    Run 'dj-doctor scan' for a full health check before your next set.
    DJ Doctor is read-only: it diagnoses and recommends, but never changes
    your system.
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command()
@click.option(
    "--only",
    "only",
    multiple=True,
    help="Scan only specific categories (repeatable): "
    + ", ".join(CATEGORY_KEYS),
)
@click.option("--verbose", "-v", is_flag=True, help="Show details for OK/INFO items too.")
@click.option("--quick", "-q", is_flag=True, help="Only show CRITICAL and WARNING issues.")
@click.option(
    "--report",
    "report_fmt",
    type=click.Choice(["json", "html", "both"], case_sensitive=False),
    help="Also export the scan to a file.",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(dir_okay=False, path_type=Path),
    help="Output path for --report (defaults to ./dj-doctor-report.<ext>).",
)
@click.option("--no-banner", is_flag=True, help="Skip the ASCII banner.")
def scan(only, verbose, quick, report_fmt, output, no_banner) -> None:
    """Run a full diagnostic scan (or a subset with --only)."""
    if not no_banner:
        print_banner(console)

    if not IS_WINDOWS:
        console.print(
            "[yellow]⚠ DJ Doctor is built for Windows.[/yellow] On this OS most "
            "system checks will report as [dim]skipped[/dim], but the knowledge base "
            "commands (list-conflicts, list-devices) still work.\n"
        )

    if not is_admin() and IS_WINDOWS:
        console.print(
            "[dim]Tip: some registry and device checks are more complete when run as "
            "Administrator. DJ Doctor works without it — it'll mark anything it "
            "couldn't read as 'skipped'.[/dim]\n"
        )

    # Resolve --only aliases into canonical keys.
    selected = None
    if only:
        resolved = []
        for raw in only:
            key = ONLY_ALIASES.get(raw.lower())
            if not key:
                raise click.BadParameter(
                    f"Unknown category '{raw}'. Choose from: {', '.join(CATEGORY_KEYS)}"
                )
            resolved.append(key)
        selected = resolved

    # Run with a live spinner per module.
    with console.status("[bold magenta]Scanning…", spinner="dots") as status:

        def progress(_key: str, label: str) -> None:
            status.update(f"[bold magenta]🔍 {label}…")

        report = run_scan(only=selected, progress=progress)

    render_report(report, console=console, verbose=verbose, quick=quick)

    # Exports.
    if report_fmt:
        fmt = report_fmt.lower()
        console.print()
        if fmt in ("json", "both"):
            path = output if (output and fmt == "json") else (
                output.with_suffix(".json") if output else Path("dj-doctor-report.json")
            )
            written = write_json_report(report, path)
            console.print(f"[green]✔[/green] JSON report saved to [bold]{written}[/bold]")
        if fmt in ("html", "both"):
            path = output if (output and fmt == "html") else (
                output.with_suffix(".html") if output else Path("dj-doctor-report.html")
            )
            written = write_html_report(report, path)
            console.print(f"[green]✔[/green] HTML report saved to [bold]{written}[/bold]")

    # Exit code reflects worst severity (handy for scripts / pre-gig checklists).
    counts = report.summary_counts()
    if counts.get("critical"):
        raise SystemExit(2)
    if counts.get("warning"):
        raise SystemExit(1)


@cli.command("list-conflicts")
@click.option("--type", "type_filter", help="Filter by conflict type (e.g. optimizer).")
def list_conflicts(type_filter) -> None:
    """List every software conflict in the knowledge base."""
    table = Table(title=f"DJ Doctor — Known Conflicts ({len(KNOWN_CONFLICTS)} total)",
                  title_style="bold magenta", header_style="bold cyan")
    table.add_column("Name", style="bold")
    table.add_column("Type")
    table.add_column("Severity")
    table.add_column("What it does", overflow="fold", max_width=60)

    sev_color = {"critical": "red", "warning": "yellow", "info": "cyan"}
    shown = 0
    for c in KNOWN_CONFLICTS:
        if type_filter and c["type"] != type_filter:
            continue
        shown += 1
        table.add_row(
            c["name"],
            c["type"],
            f"[{sev_color.get(c['severity'], 'white')}]{c['severity'].upper()}[/]",
            c["description"][:140] + ("…" if len(c["description"]) > 140 else ""),
        )
    console.print(table)
    if type_filter and shown == 0:
        console.print(f"[yellow]No conflicts of type '{type_filter}'.[/yellow]")


@cli.command("list-devices")
def list_devices() -> None:
    """List every USB audio device in the knowledge base."""
    table = Table(title=f"DJ Doctor — Known Devices ({len(KNOWN_DEVICES)} total)",
                  title_style="bold magenta", header_style="bold cyan")
    table.add_column("Device", style="bold")
    table.add_column("Brand")
    table.add_column("Driver")
    table.add_column("VID/PID")
    for d in KNOWN_DEVICES:
        table.add_row(
            d["name"],
            d["brand"],
            d["driver_type"],
            ", ".join(d["vid_pid"]),
        )
    console.print(table)


@cli.command("check-device")
@click.argument("vid_pid")
def check_device(vid_pid: str) -> None:
    """Look up a device by VID:PID (e.g. 2B73:0031) or name."""
    # Accept "2B73:0031", "2B73 0031", or a name fragment.
    normalized = vid_pid.replace(":", "&PID_").replace(" ", "&PID_")
    hwid = ""
    if "&PID_" in normalized and "VID_" not in normalized:
        hwid = "VID_" + normalized
    elif normalized.upper().startswith("VID_"):
        hwid = normalized

    dev = find_device(name=vid_pid, hardware_id=hwid)
    if not dev:
        console.print(
            f"[yellow]No known device matches '{vid_pid}'.[/yellow]\n"
            "DJ Doctor only knows a curated list — your device can still work fine. "
            "Consider contributing it! See docs/adding-conflicts.md."
        )
        raise SystemExit(1)

    console.print(f"\n[bold magenta]{dev['name']}[/bold magenta]  ([cyan]{dev['brand']}[/cyan])")
    console.print(f"  VID/PID     : {', '.join(dev['vid_pid'])}")
    console.print(f"  Driver type : {dev['driver_type']}")
    console.print(f"  Notes       : {dev['notes']}")
    if dev.get("common_issues"):
        console.print("  Common issues:")
        for issue in dev["common_issues"]:
            console.print(f"    • {issue}")
    console.print()


@cli.command()
def gui() -> None:
    """Launch the graphical version (phase 2 — coming soon)."""
    try:
        from dj_doctor.gui.app import launch
    except Exception as exc:  # pragma: no cover
        console.print(
            f"[yellow]GUI not available:[/yellow] {exc}\n"
            "Install GUI extras with:  pip install \"dj-doctor[gui]\""
        )
        raise SystemExit(1) from exc
    launch()


if __name__ == "__main__":
    cli()
