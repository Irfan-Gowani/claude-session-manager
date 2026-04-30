# Claude Session Manager

A small Tkinter desktop app that watches your running [Claude Code](https://www.anthropic.com/claude-code)
sessions and gives you one place to focus, launch, resume, kill, and bridge
them. One color-coded tile per project working directory; a shared scratchpad
for moving content between sessions; an optional side-by-side bridge for
curating responses from one session into another.

By Irfan Gowani.

## Status

Windows is the verified target. A Linux backend (X11 via `wmctrl`) is included
but **hasn't been exercised against a live system yet** — bug reports welcome
once you try it.

## Features

- **Live session list.** Auto-refreshes every 2.5 s. Each tile shows the
  project name, pid, an activity-state dot (orange = working, green = done,
  red blink = waiting on a Yes/No prompt), and an approximate context-window
  percentage with a four-tier color palette. When two sessions share a
  project folder, each tile reports its own context % — even when one
  session's per-pid metadata file has gone stale after a `/clear`.
- **Fit height.** Optional checkbox that resizes the window vertically so
  every tile is visible without scrolling, capped at the monitor's work
  area.
- **Per-project preferences.** Icon, label, color, pin to top, hide, note —
  saved per cwd and persisted across runs.
- **+ Add folder.** Register a project that isn't currently running, with an
  optional auto-launch prompt.
- **Manage / Removed.** Browse every project the app has ever seen; remove
  entries (logged to `removed.jsonl` so removals are recoverable).
- **Per-tile actions** (right-click): focus the terminal, launch another
  session, resume a previous session, open a plain terminal in the cwd, open
  the folder in your file manager, copy the path, append the session's last
  response to the shared scratchpad, edit prefs, pin/hide.
- **Shared scratchpad.** A persistent plain-text pad, auto-saved on every
  edit. Right-click any running tile to drop its last assistant response into
  the pad with a header.
- **Sharing bridge.** Pair two running sessions side-by-side: pull either
  side's last response into a small editable pad, edit, and send it back into
  the other terminal as a paste. On Windows this delivers via `WM_CHAR`
  posted to the target's window queue (works with mintty / Windows Terminal /
  most GUI terminals); on other platforms it falls back to the clipboard.
- **Kill orphan.** When a Claude process is still running but its terminal is
  gone, you can terminate it from the tile's context menu.

## Requirements

- Python 3.10 or newer
- `psutil` (all platforms)
- `pywin32` (Windows only — also pulls in `win32clipboard`, `win32gui`)

## Install

```bash
git clone <repo-url> claude_session_manager
cd claude_session_manager

# (Recommended) virtualenv
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux:
source .venv/bin/activate

# Dependencies
pip install psutil           # all platforms
pip install pywin32          # Windows only

# Run
python claude_switcher.py
```

Platform notes:

- **Linux:** Wayland focus is currently unsupported; X11 only. Install
  `wmctrl` (`apt install wmctrl` / `dnf install wmctrl`) — without it, focus
  becomes a no-op and the rest of the app degrades gracefully.

## Configuration

State lives under a per-user directory:

| Platform | Path |
|----------|------|
| Windows  | `%APPDATA%\claude_switcher\` |
| Linux    | `$XDG_CONFIG_HOME/claude_switcher/` (default `~/.config/claude_switcher/`) |

Files:

- `projects.json` — per-project preferences (atomic writes; safe across
  crashes).
- `removed.jsonl` — append-only log of projects you've removed via
  Manage… → Remove. Browsable via Manage… → Removed entries.
- `scratchpad.md` — shared scratchpad content.

There's nothing to edit by hand; the dialogs cover everything.

## Keyboard

The UI is mouse-first. The keyboard bindings that exist:

- `Esc` — close any open dialog.
- `Return` — save the Edit dialog.

Broader keyboard accessibility (Tab-focusable tiles, `Return` to focus a
terminal, a key for the context menu) is on the roadmap.

## Tests

```bash
pip install pytest
python -m pytest
```

The suite is 196 fast unit tests (~1.2 s). UI dialog/Tile/App classes and
the Windows backend remain intentionally uncovered — Tk integration is
flaky and the Windows backend needs a live desktop session to exercise
meaningfully. Pure-logic UI helpers (formatters, color-tier mappings) are
covered.

A pre-commit hook runs the suite before every commit. To enable it on a
fresh clone:

```bash
git config core.hooksPath .githooks
```

(`git commit --no-verify` bypasses it; please don't.)

## Roadmap

See [BACKLOG.md](BACKLOG.md) for the live list. Highlights:

- Linux verification on a real X11 system.
- Per-user terminal-host override (iTerm2, Alacritty, PowerShell, …).
- Dock-as-sidebar mode (Float / Dock left / Dock right) with auto-snap of
  the focused terminal into the remaining half.
- More UI test coverage as the layer matures.
- Networked sessions over SSH (parked, full design notes in BACKLOG.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).
