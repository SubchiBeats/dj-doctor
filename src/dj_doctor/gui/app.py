"""CustomTkinter GUI wrapper for DJ Doctor (phase 2, structural scaffold).

This is intentionally a thin shell: it reuses the exact same ``run_scan`` engine
and reporters as the CLI, so all diagnostic logic lives in one place. The full
interactive GUI is tracked as phase-2 work — this file gives it a home and a
working "scan + view summary + export HTML" baseline.
"""

from __future__ import annotations

import threading
from pathlib import Path

from dj_doctor import TAGLINE, __version__
from dj_doctor.models import ScanReport, Severity
from dj_doctor.reporter.html_report import write_html_report
from dj_doctor.scanner import run_scan


def _require_ctk():
    try:
        import customtkinter as ctk  # noqa: F401

        return ctk
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "customtkinter is not installed. Install GUI extras with:\n"
            '    pip install "dj-doctor[gui]"'
        ) from exc


def launch() -> None:  # pragma: no cover - requires a display + customtkinter
    ctk = _require_ctk()
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    app = ctk.CTk()
    app.title(f"DJ Doctor v{__version__}")
    app.geometry("720x560")

    header = ctk.CTkLabel(
        app, text="🎧  DJ Doctor", font=ctk.CTkFont(size=28, weight="bold")
    )
    header.pack(pady=(22, 2))
    ctk.CTkLabel(app, text=TAGLINE, text_color="#9aa0ad").pack()

    output = ctk.CTkTextbox(app, width=660, height=360, font=ctk.CTkFont(family="Consolas"))
    output.pack(pady=18, padx=20, fill="both", expand=True)
    output.insert("end", "Press 'Run Scan' to check your system.\n")
    output.configure(state="disabled")

    state: dict[str, ScanReport | None] = {"report": None}

    def write(line: str) -> None:
        output.configure(state="normal")
        output.insert("end", line + "\n")
        output.see("end")
        output.configure(state="disabled")

    def do_scan() -> None:
        run_btn.configure(state="disabled", text="Scanning…")
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.configure(state="disabled")

        def worker() -> None:
            report = run_scan(progress=lambda k, label: app.after(0, write, f"🔍 {label}…"))
            state["report"] = report

            def show_summary() -> None:
                counts = report.summary_counts()
                write("")
                write("──────── Summary ────────")
                for sev in (Severity.CRITICAL, Severity.WARNING, Severity.INFO, Severity.OK):
                    write(f"  {sev.value.title():9}: {counts.get(sev.value, 0)}")
                write("")
                if counts.get("critical"):
                    write("Not gig-ready — fix the critical items.")
                elif counts.get("warning"):
                    write("Mostly fine — review the warnings.")
                else:
                    write("Looking good. Go make them dance. 🎶")
                export_btn.configure(state="normal")
                run_btn.configure(state="normal", text="Run Scan")

            app.after(0, show_summary)

        threading.Thread(target=worker, daemon=True).start()

    def do_export() -> None:
        report = state["report"]
        if not report:
            return
        path = write_html_report(report, Path.home() / "dj-doctor-report.html")
        write(f"\nHTML report saved to: {path}")

    btn_row = ctk.CTkFrame(app, fg_color="transparent")
    btn_row.pack(pady=(0, 18))
    run_btn = ctk.CTkButton(btn_row, text="Run Scan", command=do_scan, width=160)
    run_btn.grid(row=0, column=0, padx=8)
    export_btn = ctk.CTkButton(
        btn_row, text="Export HTML", command=do_export, width=160, state="disabled"
    )
    export_btn.grid(row=0, column=1, padx=8)

    app.mainloop()
