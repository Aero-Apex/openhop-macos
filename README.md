# openhop for macOS

A native macOS port of [openhop](https://openhop.cfd), the MIT-licensed helper that keeps
[OpenCode](https://opencode.ai/) going when its free-tier limit (counted per internet address) is reached.
It watches OpenCode, switches to a fresh address through Cloudflare WARP, clears the local limit lock and
sends `continue` to your chat.

Based on **openhop** (openhop.cfd), itself based on [Opencode Unlimited](https://github.com/ShadowySphinX/Opencode-Unlimited-Limit-Bypass-)
by Avatar (ShadowySphinX). This port is unofficial and not affiliated with OpenCode or Cloudflare.

![openhop](assets/ui-preview.png)

## Install

**macOS 11+.** The prebuilt DMG is Apple Silicon (arm64). On an Intel Mac, build it yourself (see below); that path is untested.

1. Install [Cloudflare WARP](https://one.one.one.one/) (free) and open it once to accept its terms.
2. Install [OpenCode](https://opencode.ai/) (Desktop and/or the `opencode` CLI).
3. Download `openhop-<version>-macos-<arch>.dmg` from [Releases](../../releases), drag **openhop** to Applications.
4. The app is ad-hoc signed, not notarized. On first launch, right-click it → **Open**, or run
   `xattr -cr /Applications/openhop.app`.
5. Open openhop and press **Fix everything**. Verify the download with the `.sha256` file next to the DMG.

Build it yourself instead: `bash install_mac.sh` (needs Xcode command line tools / Python 3).

## What it does on macOS

| Piece | How |
|---|---|
| Window | WKWebView (pywebview `cocoa`), native title bar |
| Menu bar | Status dot (🟢🟡🔴), *Open / Get a new IP / Fix everything / Quit*, Notification Center alerts |
| Background workers | Two per-user LaunchAgents (`cfd.openhop.keeper`, `cfd.openhop.guard`); restarted only after a crash |
| Open at login | LaunchAgent `cfd.openhop.app` |
| IP switching | `warp-cli` from `/Applications/Cloudflare WARP.app`, local proxy on `127.0.0.1:41987` |
| Auto-continue | `opencode run --session <id> continue`; finds the CLI in nvm/Homebrew/bun/volta locations too |
| Data & logs | `~/Library/Application Support/openhop` |
| Terminal command | `opencode` shim in `~/Library/Application Support/openhop/bin` (added to `~/.zprofile`) |

### Not available on macOS (by design)

- **OpenCode Desktop patching** (hiding the limit banner, voice typing, wordmark): rewriting `app.asar` would break
  the app's code signature, so it is skipped. The lock in `drafts.sqlite` is still cleared.
- **Leak blocker**: it is a Windows Firewall rule. The proxy still fails closed (it never sends OpenCode out on your real IP).
- **Self-update**: re-install from Releases.

## Troubleshooting

- *Press **Fix everything** first.* `openhop-doctor` (or `openhop.app/Contents/MacOS/openhop --doctor`) prints a health check.
- *WARP "not installed"*: install it from one.one.one.one, open it once, then press **Refresh**.
- *`ECONNREFUSED` in OpenCode*: the keeper isn't running; press **Fix everything**.
- Logs: `~/Library/Application Support/openhop/logs`.

## Uninstall

```bash
bash uninstall_mac.sh            # keep settings/logs
bash uninstall_mac.sh --purge    # delete everything
```

## Develop

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-mac.txt
python3 src/openhop_app.py            # run from source
python3 tools/test_mac_smoke.py       # smoke test
bash tools/build_mac.sh               # dist/openhop.app + DMG
```

macOS-specific code lives in `src/macos_*.py`; the rest of `src/` is the shared upstream code with platform branches.
The original Windows/Linux README is in [docs/UPSTREAM-README.md](docs/UPSTREAM-README.md).

## Disclaimer

This tool works around OpenCode's free-tier limit. Use it at your own risk and follow the terms of the services you use.

## License

[MIT](LICENSE). Copyright (c) 2026 Avatar (ShadowySphinX). Modifications Copyright (c) 2026 openhop (https://openhop.cfd).
macOS port modifications are released under the same license. See [NOTICE](NOTICE).
