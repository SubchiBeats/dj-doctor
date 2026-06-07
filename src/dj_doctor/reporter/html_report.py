"""Export a scan as a single self-contained, dark-themed HTML report.

No external CSS/JS/fonts — everything is inline so the file can be emailed,
zipped, or dropped into a forum post and still render anywhere.
"""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from dj_doctor import __version__
from dj_doctor.models import ScanReport, Severity

SEV_META = {
    Severity.CRITICAL: ("🔴", "Critical", "#ff4d6d"),
    Severity.WARNING: ("🟡", "Warning", "#ffd23f"),
    Severity.INFO: ("🔵", "Info", "#4cc9f0"),
    Severity.OK: ("🟢", "OK", "#52ffb8"),
    Severity.SKIPPED: ("⚪", "Skipped", "#8a8f98"),
}


def _esc(text: str) -> str:
    return html.escape(str(text or ""))


def _fix_html(fix: str) -> str:
    # Preserve newlines and render command-ish lines in a monospace block.
    if not fix:
        return ""
    return _esc(fix).replace("\n", "<br>")


def _finding_html(finding) -> str:
    emoji, label, color = SEV_META[finding.severity]
    parts = [f'<div class="finding sev-{finding.severity.value}">']
    parts.append(
        f'<div class="finding-head"><span class="badge" style="background:{color}1a;'
        f'color:{color};border-color:{color}55">{emoji} {label}</span>'
        f'<span class="finding-title">{_esc(finding.title)}</span></div>'
    )
    if finding.detail:
        parts.append(f'<div class="detail">{_esc(finding.detail)}</div>')
    if finding.fix:
        parts.append(
            f'<div class="fix"><span class="fix-label">FIX</span>'
            f'<code>{_fix_html(finding.fix)}</code></div>'
        )
    if finding.url:
        parts.append(
            f'<div class="more"><a href="{_esc(finding.url)}" target="_blank" '
            f'rel="noopener">{_esc(finding.url)}</a></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def _category_html(cat) -> str:
    counts = cat.counts()
    chips = []
    for sev in (Severity.CRITICAL, Severity.WARNING, Severity.INFO, Severity.OK):
        n = counts.get(sev.value, 0)
        if n:
            emoji, _, color = SEV_META[sev]
            chips.append(
                f'<span class="chip" style="color:{color}">{emoji} {n}</span>'
            )
    chip_html = " ".join(chips) or '<span class="chip">—</span>'

    findings = "".join(_finding_html(f) for f in cat.findings)
    # Open by default if the category has a problem.
    open_attr = "open" if cat.worst.is_problem else ""
    return (
        f'<details class="category" {open_attr}>'
        f'<summary><span class="cat-icon">{_esc(cat.icon)}</span>'
        f'<span class="cat-label">{_esc(cat.label)}</span>'
        f'<span class="cat-chips">{chip_html}</span></summary>'
        f'<div class="findings">{findings}</div>'
        f"</details>"
    )


def _system_info_html(info: dict) -> str:
    rows = []
    label_map = {
        "os": "Operating System",
        "build": "Build",
        "cpu": "CPU",
        "cpu_logical": "Logical cores",
        "ram_total_gb": "RAM (GB)",
        "machine": "Architecture",
        "hostname": "Hostname",
        "is_admin": "Running as admin",
    }
    for key, label in label_map.items():
        if key in info and info[key] not in ("", None):
            value = info[key]
            if isinstance(value, bool):  # nicer than "True"/"False"
                value = "Yes" if value else "No"
            rows.append(
                f"<tr><th>{_esc(label)}</th><td>{_esc(value)}</td></tr>"
            )
    return f'<table class="sysinfo">{"".join(rows)}</table>'


def report_to_html(report: ScanReport) -> str:
    counts = report.summary_counts()
    info = report.system_info
    try:
        ts = datetime.fromisoformat(report.finished_at)
        ts_str = ts.strftime("%Y-%m-%d %H:%M UTC")
    except (ValueError, TypeError):
        ts_str = report.finished_at or ""

    summary_cards = ""
    for sev in (Severity.CRITICAL, Severity.WARNING, Severity.OK, Severity.INFO):
        emoji, label, color = SEV_META[sev]
        n = counts.get(sev.value, 0)
        summary_cards += (
            f'<div class="card" style="border-color:{color}55">'
            f'<div class="card-num" style="color:{color}">{n}</div>'
            f'<div class="card-label">{emoji} {label}</div></div>'
        )

    crit = counts.get("critical", 0)
    warn = counts.get("warning", 0)
    if crit:
        verdict, vcolor = "Not gig-ready — fix the critical items below.", "#ff4d6d"
    elif warn:
        verdict, vcolor = "Mostly fine — review the warnings before your set.", "#ffd23f"
    else:
        verdict, vcolor = "Looking good. Go make them dance. 🎶", "#52ffb8"

    categories_html = "".join(_category_html(c) for c in report.categories)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DJ Doctor Report — {_esc(ts_str)}</title>
<style>
  :root {{
    --bg:#0b0c10; --panel:#15161d; --panel2:#1c1e27; --text:#e8e8ef;
    --muted:#9aa0ad; --accent:#b14cff; --accent2:#4cc9f0; --border:#2a2c38;
  }}
  * {{ box-sizing:border-box; }}
  body {{
    margin:0; background:
      radial-gradient(1200px 600px at 80% -10%, #2a1140 0%, transparent 60%),
      radial-gradient(900px 500px at -10% 10%, #06283d 0%, transparent 55%),
      var(--bg);
    color:var(--text); font-family:Segoe UI, Roboto, Helvetica, Arial, sans-serif;
    line-height:1.5; padding:0 0 80px;
  }}
  .wrap {{ max-width:920px; margin:0 auto; padding:0 20px; }}
  header.hero {{
    text-align:center; padding:48px 20px 28px;
  }}
  .logo {{
    font-size:40px; font-weight:800; letter-spacing:1px;
    background:linear-gradient(90deg,var(--accent),var(--accent2));
    -webkit-background-clip:text; background-clip:text; color:transparent;
  }}
  .tagline {{ color:var(--muted); margin-top:6px; }}
  .meta {{ color:var(--muted); font-size:13px; margin-top:10px; }}
  .verdict {{
    text-align:center; font-size:18px; font-weight:700; margin:8px 0 26px;
    color:{vcolor};
  }}
  .cards {{ display:flex; gap:14px; justify-content:center; flex-wrap:wrap; margin-bottom:30px; }}
  .card {{
    background:var(--panel); border:1px solid var(--border); border-radius:14px;
    padding:16px 22px; min-width:110px; text-align:center;
  }}
  .card-num {{ font-size:30px; font-weight:800; }}
  .card-label {{ color:var(--muted); font-size:13px; margin-top:2px; }}
  h2.section {{ font-size:15px; text-transform:uppercase; letter-spacing:2px;
    color:var(--muted); margin:34px 0 12px; }}
  table.sysinfo {{ width:100%; border-collapse:collapse; background:var(--panel);
    border:1px solid var(--border); border-radius:12px; overflow:hidden; }}
  table.sysinfo th, table.sysinfo td {{ text-align:left; padding:9px 14px;
    border-bottom:1px solid var(--border); font-size:14px; }}
  table.sysinfo th {{ color:var(--muted); font-weight:600; width:200px; }}
  table.sysinfo tr:last-child th, table.sysinfo tr:last-child td {{ border-bottom:none; }}
  details.category {{
    background:var(--panel); border:1px solid var(--border); border-radius:14px;
    margin-bottom:14px; overflow:hidden;
  }}
  details.category > summary {{
    cursor:pointer; list-style:none; padding:16px 18px; display:flex;
    align-items:center; gap:12px; font-weight:700; user-select:none;
  }}
  details.category > summary::-webkit-details-marker {{ display:none; }}
  details.category > summary:hover {{ background:var(--panel2); }}
  .cat-icon {{ font-size:18px; }}
  .cat-label {{ flex:1; }}
  .cat-chips .chip {{ font-size:13px; margin-left:8px; font-weight:700; }}
  .findings {{ padding:4px 18px 16px; }}
  .finding {{
    border-left:3px solid var(--border); padding:12px 14px; margin:10px 0;
    background:var(--panel2); border-radius:0 10px 10px 0;
  }}
  .finding.sev-critical {{ border-left-color:#ff4d6d; }}
  .finding.sev-warning {{ border-left-color:#ffd23f; }}
  .finding.sev-info {{ border-left-color:#4cc9f0; }}
  .finding.sev-ok {{ border-left-color:#52ffb8; }}
  .finding.sev-skipped {{ border-left-color:#8a8f98; }}
  .finding-head {{ display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }}
  .badge {{ font-size:12px; font-weight:700; padding:2px 9px; border-radius:999px;
    border:1px solid; white-space:nowrap; }}
  .finding-title {{ font-weight:600; }}
  .detail {{ color:var(--muted); margin-top:7px; font-size:14px; }}
  .fix {{ margin-top:9px; }}
  .fix-label {{ display:inline-block; font-size:11px; font-weight:800; letter-spacing:1px;
    color:#0b0c10; background:var(--accent2); padding:1px 7px; border-radius:5px;
    margin-right:8px; vertical-align:middle; }}
  .fix code {{ font-family:Consolas, Menlo, monospace; font-size:13px;
    background:#0d0e14; padding:8px 11px; border-radius:8px; display:inline-block;
    margin-top:6px; color:#d7e0ff; border:1px solid var(--border); white-space:pre-wrap; }}
  .more a {{ color:var(--accent2); font-size:13px; }}
  .share {{
    margin-top:36px; background:linear-gradient(90deg, #2a114033, #06283d33);
    border:1px solid var(--border); border-radius:14px; padding:18px 20px; color:var(--muted);
  }}
  .share b {{ color:var(--text); }}
  footer {{ text-align:center; color:var(--muted); font-size:12px; margin-top:40px; }}
  footer a {{ color:var(--accent2); }}
</style>
</head>
<body>
  <header class="hero">
    <div class="logo">🎧 DJ Doctor</div>
    <div class="tagline">Diagnosing your setup so you can focus on the mix.</div>
    <div class="meta">Report generated {_esc(ts_str)} · DJ Doctor v{_esc(report.app_version or __version__)} · read-only diagnostic</div>
  </header>

  <div class="wrap">
    <div class="verdict">{_esc(verdict)}</div>
    <div class="cards">{summary_cards}</div>

    <h2 class="section">System</h2>
    {_system_info_html(info)}

    <h2 class="section">Diagnostics</h2>
    {categories_html}

    <div class="share">
      <b>Sharing this for help?</b> Post this report (or a screenshot of it) when
      asking on a DJ/producer forum, Reddit, or a manufacturer support thread. It
      contains no personal data beyond your hostname and hardware summary, and it
      gives whoever's helping you the full picture at a glance.
    </div>

    <footer>
      Generated by <a href="https://github.com/SubchiBeats/dj-doctor" target="_blank" rel="noopener">DJ Doctor</a>
      — a read-only USB audio diagnostics tool. It never changes your system.
    </footer>
  </div>
</body>
</html>"""


def write_html_report(report: ScanReport, path: str | Path) -> Path:
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_to_html(report), encoding="utf-8")
    return path
