"""macOS launchd integration for openhop.

Replaces the Windows Scheduled Tasks / Registry Run key used by the upstream
source.  Worker daemons (keeper and guard) and the tray application are managed
as per-user LaunchAgents so nothing needs root privileges.
"""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from pathlib import Path

LABEL_PREFIX = "cfd.openhop"
LABEL_KEEPER = f"{LABEL_PREFIX}.keeper"
LABEL_GUARD = f"{LABEL_PREFIX}.guard"
LABEL_APP = f"{LABEL_PREFIX}.app"

AGENTS_DIR = Path.home() / "Library" / "LaunchAgents"
DEST_DIR = Path.home() / "Library" / "Application Support" / "openhop"
LOGS_DIR = DEST_DIR / "logs"


def _entry_command() -> list[str]:
    """Command used by all LaunchAgents (frozen app or source checkout)."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    entry = Path(__file__).resolve().parent / "openhop_app.py"
    return [sys.executable, str(entry)]


def plist_path(label: str) -> Path:
    return AGENTS_DIR / f"{label}.plist"


def is_installed(label: str) -> bool:
    return plist_path(label).is_file()


def _write_plist(label: str, arguments: list[str], *, keep_alive: bool = False) -> Path:
    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    path = plist_path(label)
    payload = {
        "Label": label,
        "ProgramArguments": arguments,
        "RunAtLoad": True,
        # Restart only after a crash. A clean exit (e.g. "another copy already holds the lock")
        # must not be respawned in a loop.
        "KeepAlive": {"SuccessfulExit": False} if keep_alive else False,
        "ThrottleInterval": 10,
        "ProcessType": "Background" if keep_alive else "Interactive",
        "StandardOutPath": str(LOGS_DIR / f"{label}.out.log"),
        "StandardErrorPath": str(LOGS_DIR / f"{label}.err.log"),
    }
    with path.open("wb") as fh:
        plistlib.dump(payload, fh)
    return path


def _launchctl(*args: str, timeout: float = 6.0) -> subprocess.CompletedProcess[str]:
    """Run launchctl; a hang or missing binary becomes a failed result instead of an exception."""
    try:
        return subprocess.run(
            ["launchctl", *args], capture_output=True, text=True, timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(["launchctl", *args], 124, "", "launchctl timed out")
    except OSError as exc:
        return subprocess.CompletedProcess(["launchctl", *args], 127, "", str(exc))


def _apply(label: str, path: Path, enable: bool) -> bool:
    if enable:
        _launchctl("bootout", f"gui/{os.getuid()}/{label}")
        result = _launchctl("bootstrap", f"gui/{os.getuid()}", str(path))
        return result.returncode == 0
    _launchctl("bootout", f"gui/{os.getuid()}/{label}")
    path.unlink(missing_ok=True)
    return True


def install_worker(role: str, enable: bool, *, start: bool = True) -> bool:
    """Enable/disable a background worker LaunchAgent (keeper or guard)."""
    role = role.lower()
    if role not in ("keeper", "guard"):
        raise ValueError(f"unknown worker role: {role}")
    label = LABEL_KEEPER if role == "keeper" else LABEL_GUARD
    if not enable:
        return _apply(label, plist_path(label), False)
    path = _write_plist(label, [*_entry_command(), "--worker", role], keep_alive=True)
    return _apply(label, path, True) if start else True


def install_app(enable: bool, *, start: bool = True) -> bool:
    """Enable/disable launching openhop (in the tray) at login."""
    label = LABEL_APP
    if not enable:
        return _apply(label, plist_path(label), False)
    path = _write_plist(label, [*_entry_command(), "--tray"])
    return _apply(label, path, True) if start else True


def kickstart(label: str) -> bool:
    """Start the job if it isn't running (no -k: never kill a healthy worker)."""
    return _launchctl("kickstart", f"gui/{os.getuid()}/{label}").returncode == 0
