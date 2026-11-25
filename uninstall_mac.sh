#!/bin/bash
# Remove openhop from macOS: app, LaunchAgents, shell PATH entry and (optionally) its data.
set -uo pipefail

for l in app keeper guard; do
  launchctl bootout "gui/$(id -u)/cfd.openhop.$l" >/dev/null 2>&1 || true
  rm -f "$HOME/Library/LaunchAgents/cfd.openhop.$l.plist"
done
pkill -f "openhop.app/Contents/MacOS/openhop" >/dev/null 2>&1 || true

# Point OpenCode back at a direct connection
SVC="$HOME/.config/opencode/service.json"
if [ -f "$SVC" ] && command -v python3 >/dev/null; then
  python3 - "$SVC" <<'PY'
import json, sys
p = sys.argv[1]
try:
    d = json.load(open(p))
    env = d.get("env")
    if isinstance(env, dict):
        for k in [k for k, v in env.items() if "127.0.0.1:41987" in str(v)] + ["NO_PROXY", "no_proxy"]:
            env.pop(k, None)
        json.dump(d, open(p, "w"), indent=2)
except Exception as e:
    print("could not clean service.json:", e)
PY
fi

# Remove the PATH line openhop added
if [ -f "$HOME/.zprofile" ]; then
  grep -v -e "# openhop PATH" -e "openhop/bin" "$HOME/.zprofile" > "$HOME/.zprofile.tmp" && mv "$HOME/.zprofile.tmp" "$HOME/.zprofile"
fi

rm -rf "/Applications/openhop.app" "$HOME/Applications/openhop.app"
command -v warp-cli >/dev/null && warp-cli disconnect >/dev/null 2>&1 || true

if [ "${1:-}" = "--purge" ]; then
  rm -rf "$HOME/Library/Application Support/openhop"
  echo "openhop and its data were removed."
else
  echo "openhop was removed. Settings and logs are kept in ~/Library/Application Support/openhop (use --purge to delete them)."
fi
