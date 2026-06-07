"""Thin, defensive helpers for talking to Windows.

Everything here is *read-only*. We shell out to PowerShell / powercfg / WMI and
parse the results. On a non-Windows box (or when a command is missing) these
raise :class:`PlatformError` so callers can degrade gracefully into a SKIPPED
finding instead of crashing the whole scan.
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from typing import Any

IS_WINDOWS = sys.platform == "win32"


class PlatformError(RuntimeError):
    """Raised when a Windows-only operation can't be performed."""


def require_windows() -> None:
    if not IS_WINDOWS:
        raise PlatformError(
            f"This check only runs on Windows (detected: {platform.system()})."
        )


def is_admin() -> bool:
    """True if the current process is elevated. Never raises."""
    if not IS_WINDOWS:
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_powershell(script: str, timeout: int = 30) -> str:
    """Run a PowerShell snippet and return stdout. Raises on failure."""
    require_windows()
    try:
        completed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:  # pragma: no cover - PowerShell missing
        raise PlatformError("PowerShell was not found on this system.") from exc
    except subprocess.TimeoutExpired as exc:
        raise PlatformError(f"PowerShell command timed out after {timeout}s.") from exc

    if completed.returncode != 0:
        err = (completed.stderr or "").strip() or "unknown PowerShell error"
        raise PlatformError(err)
    return completed.stdout


def run_command(args: list[str], timeout: int = 30) -> str:
    """Run an arbitrary read-only command (e.g. powercfg) and return stdout."""
    require_windows()
    try:
        completed = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError as exc:
        raise PlatformError(f"Command not found: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise PlatformError(f"Command timed out: {' '.join(args)}") from exc
    # powercfg returns non-zero for some informational queries; surface stdout anyway
    if completed.returncode != 0 and not completed.stdout:
        err = (completed.stderr or "").strip() or "unknown error"
        raise PlatformError(err)
    return completed.stdout


def ps_json(script: str, timeout: int = 30, depth: int = 5) -> Any:
    """Run PowerShell, pipe through ConvertTo-Json, and parse the result.

    Always returns a *list* of objects for consistency (PowerShell collapses a
    single object to a dict, and an empty result to an empty string).
    """
    out = run_powershell(
        f"{script} | ConvertTo-Json -Depth {depth} -Compress", timeout=timeout
    ).strip()
    if not out:
        return []
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        raise PlatformError(f"Could not parse PowerShell output: {exc}") from exc
    if isinstance(data, dict):
        return [data]
    return data


def get_system_info() -> dict[str, Any]:
    """Best-effort machine summary for the report header. Never raises."""
    info: dict[str, Any] = {
        "os": f"{platform.system()} {platform.release()}",
        "os_version": platform.version(),
        "machine": platform.machine(),
        "hostname": platform.node(),
        "python": platform.python_version(),
        "is_admin": is_admin(),
    }

    try:
        import psutil

        vm = psutil.virtual_memory()
        info["ram_total_gb"] = round(vm.total / (1024**3), 1)
        info["cpu_logical"] = psutil.cpu_count(logical=True)
        info["cpu_physical"] = psutil.cpu_count(logical=False)
    except Exception:
        pass

    # CPU brand string (Windows-only, read-only registry peek)
    if IS_WINDOWS:
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                info["cpu"] = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except Exception:
            info["cpu"] = platform.processor()

        try:
            win = ps_json(
                "Get-CimInstance Win32_OperatingSystem | "
                "Select-Object Caption, BuildNumber"
            )
            if win:
                info["os"] = win[0].get("Caption", info["os"]).strip()
                info["build"] = win[0].get("BuildNumber", "")
        except Exception:
            pass
    else:
        info["cpu"] = platform.processor()

    return info
