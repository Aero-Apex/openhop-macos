"""macOS compatibility shims for the Windows-oriented openhop source.

The upstream code uses a handful of Win32 APIs directly (``ctypes.windll``,
``ctypes.WinDLL``, ``winreg`` and ``os.startfile``).  Those calls are either
wrapped in ``try/except`` or guarded by ``sys.platform == "win32"``, so a set of
harmless no-op stand-ins is enough to let the shared logic run on macOS.

Import this module once, before any of the openhop modules, from the entry
points (``openhop_app.py`` and ``openhop_tray.py``).  On non-macOS platforms
``install()`` does nothing.
"""

from __future__ import annotations

import os
import subprocess
import sys
import types

IS_MAC = sys.platform == "darwin"


class _NoopDLL:
    """A fake Win32 DLL: every attribute is a callable returning 0."""

    def __init__(self, name: str = "") -> None:
        self._name = name

    def __getattr__(self, name: str):
        if name.startswith("__"):
            raise AttributeError(name)

        def _noop(*_args, **_kwargs):
            return 0

        return _noop

    def __repr__(self) -> str:  # pragma: no cover - diagnostics only
        return f"<macOS no-op Win32 DLL {self._name!r}>"


class _Windll:
    def __getattr__(self, name: str) -> _NoopDLL:
        if name.startswith("__"):
            raise AttributeError(name)
        return _NoopDLL(name)


def _make_winreg() -> types.ModuleType:
    mod = types.ModuleType("winreg")
    mod.HKEY_CLASSES_ROOT = 0x80000000
    mod.HKEY_CURRENT_USER = 0x80000001
    mod.HKEY_LOCAL_MACHINE = 0x80000002
    mod.HKEY_USERS = 0x80000003
    mod.REG_SZ = 1
    mod.REG_EXPAND_SZ = 2
    mod.REG_DWORD = 4
    mod.KEY_READ = 0x20019
    mod.KEY_WRITE = 0x20006
    mod.KEY_SET_VALUE = 0x0002
    mod.KEY_CREATE_SUB_KEY = 0x0004

    class _RegError(OSError):
        pass

    def _unsupported(*_args, **_kwargs):
        raise _RegError("the Windows registry is not available on macOS")

    for _name in (
        "OpenKey", "CreateKey", "CreateKeyEx", "QueryValueEx", "SetValueEx",
        "DeleteValue", "DeleteKey", "CloseKey", "QueryInfoKey", "EnumKey",
        "EnumValue", "ConnectRegistry",
    ):
        setattr(mod, _name, _unsupported)
    return mod


def _startfile(path, operation=None, arguments=None):
    """Minimal ``os.startfile`` replacement using macOS ``open``."""
    cmd = ["open"]
    if operation:
        cmd += ["-a", str(operation)]
    if arguments:
        cmd.append(str(arguments))
    cmd.append(str(path))
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def install() -> None:
    """Install the shims. Safe to call more than once."""
    if not IS_MAC:
        return

    import ctypes

    if not hasattr(ctypes, "windll"):
        ctypes.windll = _Windll()
    if not hasattr(ctypes, "WinDLL"):
        ctypes.WinDLL = lambda name, *_a, **_k: _NoopDLL(name)

    if "winreg" not in sys.modules:
        sys.modules["winreg"] = _make_winreg()

    if not hasattr(os, "startfile"):
        os.startfile = _startfile

    for _const in ("CREATE_NO_WINDOW", "DETACHED_PROCESS", "CREATE_NEW_PROCESS_GROUP"):
        if not hasattr(subprocess, _const):
            setattr(subprocess, _const, 0)

    # POSIX Popen rejects non-zero creationflags (a Windows-only argument); drop them everywhere.
    if not getattr(subprocess.Popen, "_openhop_patched", False):
        _orig_init = subprocess.Popen.__init__

        def _init(self, *args, **kwargs):
            if kwargs.get("creationflags"):
                kwargs["creationflags"] = 0
                kwargs.setdefault("start_new_session", True)
            kwargs.pop("startupinfo", None)
            _orig_init(self, *args, **kwargs)

        subprocess.Popen.__init__ = _init  # type: ignore[assignment]
        subprocess.Popen._openhop_patched = True  # type: ignore[attr-defined]

    if not hasattr(sys, "getwindowsversion"):
        sys.getwindowsversion = lambda: (10, 0, 0, 0, "")  # type: ignore[attr-defined]


install()
