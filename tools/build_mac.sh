#!/bin/bash
# Build a standalone openhop.app (PyInstaller, no system Python needed) and a DMG.
#   bash tools/build_mac.sh            -> dist/openhop.app and dist/openhop-<version>-macos-<arch>.dmg
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VERSION="$(sed -n 's/^VERSION = "\(.*\)"/\1/p' src/ouc_common.py | head -1)"
ARCH="$(uname -m)"
VENV="$ROOT/.build-venv"

echo "==> openhop $VERSION ($ARCH)"
[ -x "$VENV/bin/python3" ] || python3 -m venv "$VENV"
"$VENV/bin/python3" -m pip install --quiet --upgrade pip
"$VENV/bin/python3" -m pip install --quiet -r requirements-mac.txt "pyinstaller>=6"

# Icon: .icns from the brand PNG
ICONSET="$ROOT/build/openhop.iconset"; ICNS="$ROOT/build/openhop.icns"
rm -rf "$ICONSET" dist/openhop.app && mkdir -p "$ICONSET"
SRC_PNG="$ROOT/assets/brand/openhop-icon-1024.png"
for spec in 16:icon_16x16 32:icon_16x16@2x 32:icon_32x32 64:icon_32x32@2x 128:icon_128x128 \
            256:icon_128x128@2x 256:icon_256x256 512:icon_256x256@2x 512:icon_512x512 1024:icon_512x512@2x; do
  sips -z "${spec%%:*}" "${spec%%:*}" "$SRC_PNG" --out "$ICONSET/${spec##*:}.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$ICNS"

# Every module is imported lazily somewhere, so list them all.
HIDDEN=()
for f in src/*.py; do m="$(basename "$f" .py)"; HIDDEN+=(--hidden-import "$m"); done

"$VENV/bin/python3" -m PyInstaller --noconfirm --clean --windowed --name openhop \
  --icon "$ICNS" --osx-bundle-identifier cfd.openhop.app \
  --paths "$ROOT/src" \
  --add-data "$ROOT/src/ui:ui" --add-data "$ROOT/src/assets:assets" --add-data "$ROOT/src:src" \
  --hidden-import webview.platforms.cocoa --hidden-import objc --hidden-import AppKit \
  --hidden-import Foundation --hidden-import WebKit --hidden-import PyObjCTools.AppHelper \
  --exclude-module tkinter --exclude-module pystray._win32 --exclude-module pystray._xorg \
  "${HIDDEN[@]}" \
  --distpath dist --workpath build/pyi --specpath build \
  "$ROOT/src/openhop_app.py"

APP="dist/openhop.app"
for k in CFBundleShortVersionString CFBundleVersion; do
  /usr/libexec/PlistBuddy -c "Set :$k $VERSION" "$APP/Contents/Info.plist" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :$k string $VERSION" "$APP/Contents/Info.plist"
done
/usr/libexec/PlistBuddy -c "Add :NSHighResolutionCapable bool true" "$APP/Contents/Info.plist" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :LSMinimumSystemVersion string 11.0" "$APP/Contents/Info.plist" 2>/dev/null || true
codesign --force --deep --sign - "$APP"

# DMG with an Applications shortcut
DMG="dist/openhop-$VERSION-macos-$ARCH.dmg"
STAGE="$ROOT/build/dmg"; rm -rf "$STAGE" "$DMG"; mkdir -p "$STAGE"
cp -R "$APP" "$STAGE/"; ln -s /Applications "$STAGE/Applications"
hdiutil create -quiet -volname "openhop $VERSION" -srcfolder "$STAGE" -ov -format UDZO "$DMG"
( cd dist && shasum -a 256 "$(basename "$DMG")" > "$(basename "$DMG").sha256" )
echo "==> $DMG"
