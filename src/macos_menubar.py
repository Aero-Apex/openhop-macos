"""Native macOS menu bar icon for openhop.

pystray's darwin backend starts its own NSApplication loop, which crashes when
it runs alongside pywebview's Cocoa/WebKit loop.  This module creates an
``NSStatusItem`` on the main thread instead, with the same four actions as the
Windows tray icon.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

_item = None
_target = None
_image = None


def _installed() -> bool:
    return sys.platform == "darwin"


try:
    if _installed():
        import objc
        from AppKit import (
            NSImage,
            NSMenu,
            NSMenuItem,
            NSObject,
            NSStatusBar,
            NSVariableStatusItemLength,
        )

        class _MenuTarget(NSObject):
            """Objective-C action target; keeps the Python callbacks alive."""

            def initWithCallbacks_(self, callbacks):
                self = objc.super(_MenuTarget, self).init()
                if self is None:
                    return None
                self._callbacks = callbacks
                return self

            @objc.python_method
            def _call(self, name: str) -> None:
                fn = (self._callbacks or {}).get(name)
                if fn:
                    try:
                        fn()
                    except Exception as exc:
                        print(f"openhop menu action {name} failed: {exc}", file=sys.stderr)

            def open_(self, _sender):
                self._call("open")

            def hop_(self, _sender):
                self._call("hop")

            def fix_(self, _sender):
                self._call("fix_all")

            def quit_(self, _sender):
                self._call("quit")

except Exception as _exc:  # pragma: no cover - only on non-macOS or broken pyobjc
    _IMPORT_ERROR = _exc
else:
    _IMPORT_ERROR = None


_status_entry = None
_DOT = {"ok": "\U0001F7E2", "warn": "\U0001F7E1", "busy": "\U0001F7E1", "bad": "\U0001F534"}


def _apply_status(status: str, text: str) -> None:
    if _item is not None:
        _item.setTitle_(_DOT.get(status, ""))
    if _status_entry is not None:
        _status_entry.setTitle_(text or "openhop")


def set_status(status: str, text: str) -> None:
    """Update the dot next to the menu bar icon and the first menu line (any thread)."""
    if not _installed() or _IMPORT_ERROR is not None:
        return
    try:
        from PyObjCTools.AppHelper import callAfter
        callAfter(_apply_status, status, text)
    except Exception:
        pass


def _osa(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def system_notify(title: str, body: str) -> None:
    """Show a Notification Center banner (no extra permissions needed)."""
    import subprocess
    try:
        subprocess.Popen(
            ["osascript", "-e", f'display notification "{_osa(body or " ")}" with title "{_osa(title)}"'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
        )
    except Exception:
        pass


class MacTrayAdapter:
    """Stand-in for ``openhop_tray.Tray``: menu bar status, notifications, same ``notify``/``alive`` API."""

    alive = True
    POLL_SECONDS = 15.0
    REPEAT_SECONDS = 600.0

    def __init__(self, callbacks: dict[str, Callable[[], None]], api=None) -> None:
        import threading
        self._callbacks = callbacks
        self._api = api
        self._last: dict[str, float] = {}
        self._last_hops: int | None = None
        self._last_status = ""
        self._stop = threading.Event()
        if api is not None:
            threading.Thread(target=self._watch, name="openhop-menubar-watch", daemon=True).start()

    def notify(self, kind: str = "info", title: str = "", body: str = "", *_a, key: str | None = None,
               force: bool = False, **_kw) -> None:
        import time
        key = key or f"{kind}:{title}"
        now = time.time()
        if not force and now - self._last.get(key, 0) < self.REPEAT_SECONDS:
            return
        self._last[key] = now
        system_notify(title, body)

    def _watch(self) -> None:
        import time
        time.sleep(5)
        while not self._stop.is_set():
            try:
                state = self._api.get_state_cached(max_age=60.0) or {}
                health = state.get("health") or {}
                stats = state.get("stats") or {}
                status = str(health.get("status", "") or "")
                title = str(health.get("title", "") or "")
                set_status(status, f"openhop: {title}" if title else "openhop")
                hops = int(stats.get("hops", 0) or 0)
                if self._last_hops is not None and hops > self._last_hops:
                    self.notify("hop", "New IP", "openhop switched to a new address. Your chat continues.",
                                key="hop", force=True)
                self._last_hops = hops
                if status == "bad" and self._last_status != "bad":
                    self.notify("problem", "openhop needs attention", title or "Open openhop and press Fix everything.")
                self._last_status = status
            except Exception:
                pass
            self._stop.wait(self.POLL_SECONDS)

    def stop(self) -> None:
        self._stop.set()

    def show(self) -> None:
        fn = self._callbacks.get("open")
        if fn:
            fn()


def install(icon_path: Path | None, callbacks: dict[str, Callable[[], None]]) -> bool:
    """Add the menu bar icon. Safe to call from pywebview event handlers.

    AppKit objects must be created on the main thread, so the real work is
    scheduled on the main run loop with ``AppHelper.callAfter``.
    """
    global _item, _target, _image
    if not _installed() or _IMPORT_ERROR is not None:
        return False
    try:
        from PyObjCTools.AppHelper import callAfter
        callAfter(_build, icon_path, callbacks)
        return True
    except Exception as exc:
        print(f"openhop menu bar scheduling failed: {exc}", file=sys.stderr)
        return False


def _build(icon_path: Path | None, callbacks: dict[str, Callable[[], None]]) -> None:
    global _item, _target, _image, _status_entry
    try:
        _target = _MenuTarget.alloc().initWithCallbacks_(callbacks)
        menu = NSMenu.alloc().init()
        _status_entry = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("openhop", None, "")
        _status_entry.setEnabled_(False)
        menu.addItem_(_status_entry)
        menu.addItem_(NSMenuItem.separatorItem())
        for title, action in (
            ("Open openhop", "open:"),
            ("Get a new IP", "hop:"),
            ("Fix everything", "fix:"),
            ("Quit openhop", "quit:"),
        ):
            entry = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, action, "")
            entry.setTarget_(_target)
            menu.addItem_(entry)
        status = NSStatusBar.systemStatusBar()
        _item = status.statusItemWithLength_(NSVariableStatusItemLength)
        if icon_path and Path(icon_path).is_file():
            _image = NSImage.alloc().initWithContentsOfFile_(str(icon_path))
            if _image is not None:
                _image.setSize_((18, 18))
                _item.setImage_(_image)
            else:
                _item.setTitle_("openhop")
        else:
            _item.setTitle_("openhop")
        _item.setMenu_(menu)
        return True
    except Exception as exc:
        print(f"openhop menu bar failed: {exc}", file=sys.stderr)
        return False
