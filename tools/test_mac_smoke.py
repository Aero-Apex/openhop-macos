"""macOS smoke test: every module imports, paths resolve, launchd + menu bar helpers behave.

    python3 tools/test_mac_smoke.py
"""

from __future__ import annotations

import importlib
import sys
import tempfile
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


for mod in sorted(p.stem for p in SRC.glob("*.py")):
    if mod == "opencode_extras_js":
        continue
    try:
        importlib.import_module(mod)
        check(f"import {mod}", True)
    except Exception as exc:  # noqa: BLE001
        check(f"import {mod}", False, repr(exc))

import ouc_common as c  # noqa: E402

check("state dir is ~/Library/Application Support/openhop",
      str(c.DEST_DIR).endswith("Library/Application Support/openhop"), str(c.DEST_DIR))
cli = c.find_opencode_cli()
check("opencode CLI is not the Desktop GUI", not cli or ".app/Contents/" not in cli, str(cli))

import macos_compat  # noqa: E402
import subprocess  # noqa: E402

try:
    subprocess.Popen(["true"], creationflags=0x08000000 | 0x8).wait()
    check("Popen(creationflags) is tolerated", True)
except ValueError as exc:
    check("Popen(creationflags) is tolerated", False, str(exc))

import macos_launchd as L  # noqa: E402

check("launchctl failure never raises", L._launchctl("print", "gui/0/does.not.exist").returncode != 0)
with tempfile.TemporaryDirectory() as td:
    L.AGENTS_DIR = Path(td)
    path = L._write_plist("cfd.openhop.test", ["/usr/bin/true"], keep_alive=True)
    import plistlib
    data = plistlib.loads(path.read_bytes())
    check("worker plist does not respawn clean exits", data["KeepAlive"] == {"SuccessfulExit": False})

import macos_polish  # noqa: E402

html = macos_polish.polish_html("<head></head>Open with Windows \"Segoe UI\"")
check("UI copy is localized", "Open at login" in html and "Windows" not in html.split("</style>")[-1])

print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
