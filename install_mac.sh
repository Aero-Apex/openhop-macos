#!/bin/bash
# openhop for macOS: build from source and install to /Applications (or ~/Applications).
# Prefer the prebuilt DMG from the Releases page; use this if you want to build it yourself.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
[ "$(uname)" = "Darwin" ] || { echo "This installer is for macOS."; exit 1; }

echo "==> building openhop.app"
bash "$ROOT/tools/build_mac.sh"

DEST="/Applications"
[ -w "$DEST" ] || { DEST="$HOME/Applications"; mkdir -p "$DEST"; }

echo "==> stopping any running copy"
for l in app keeper guard; do launchctl bootout "gui/$(id -u)/cfd.openhop.$l" >/dev/null 2>&1 || true; done
pkill -f "openhop.app/Contents/MacOS/openhop" >/dev/null 2>&1 || true
sleep 1

echo "==> installing to $DEST/openhop.app"
rm -rf "$DEST/openhop.app"
cp -R "$ROOT/dist/openhop.app" "$DEST/openhop.app"
xattr -cr "$DEST/openhop.app" 2>/dev/null || true

echo
echo "==> done. Start it with:  open -a openhop"
echo "    Needs Cloudflare WARP (free): https://one.one.one.one/"
