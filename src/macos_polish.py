"""macOS wording / styling for the shared UI.

The HTML is shared with the Windows build, so the macOS port rewrites the few
Windows-specific strings at load time instead of forking the 400 KB file.
Controls that cannot work on macOS (Windows Firewall leak blocker, custom
window buttons) are hidden rather than left as dead switches.
"""

from __future__ import annotations

_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    # fonts: prefer the system UI font
    ('"Inter", "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif',
     '"Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, sans-serif'),
    ('"Bahnschrift", "DIN Alternate", "Segoe UI", sans-serif',
     '"Bahnschrift", "DIN Alternate", -apple-system, "SF Pro Display", sans-serif'),
    # copy
    ("Open with Windows", "Open at login"),
    ("Automatic follows your Windows language.", "Automatic follows your macOS language."),
    ("Turns protection on by itself every time you sign in to Windows, so you don't have to open openhop.",
     "Turns protection on by itself every time you log in to your Mac, so you don't have to open openhop."),
    ("Registers the Keeper and Guard tasks in Windows Task Scheduler (at logon).",
     "Registers the Keeper and Guard as launchd LaunchAgents (~/Library/LaunchAgents)."),
    ("HKCU Run entry with --tray.", "LaunchAgent cfd.openhop.app with --tray."),
    ("OpenCode.exe wired to the local proxy 127.0.0.1:41987.",
     "OpenCode.app wired to the local proxy 127.0.0.1:41987."),
    ("OpenCode.exe conectado al proxy local 127.0.0.1:41987.",
     "OpenCode.app conectado al proxy local 127.0.0.1:41987."),
    ("Starts openhop hidden in the tray every time you sign in, so the popups and the status dot are always there.",
     "Starts openhop in the menu bar every time you log in, so it is always there."),
)

# Dead on macOS: Windows Firewall rule and the Win32 window buttons.
_HIDE_CSS = (
    "<style id=\"openhop-mac\">"
    ".win-btn{display:none!important}"
    "#winMin,#winMax,#winClose{display:none!important}"
    "</style>"
)


def polish_html(html: str) -> str:
    for old, new in _REPLACEMENTS:
        html = html.replace(old, new)
    if "</head>" in html:
        return html.replace("</head>", _HIDE_CSS + "</head>", 1)
    return _HIDE_CSS + html
