# Backlog

Tracked work that hasn't been started. Items get removed when shipped.
Keep this file tight — drop things that no longer matter rather than
accumulating stale notes.

## Near-term

- **Cross-platform support.** Today the scanner uses `psutil` (portable), but
  window focus relies on `win32gui` / `win32process` / `win32con` and the
  detection heuristics assume Windows path separators. Plan:
  - Gate the Windows imports behind `sys.platform == "win32"`.
  - Extract a tiny `platform_backend` module with a `focus_window(hwnd)` and
    `find_window_for_pid(pid)` interface.
  - Linux backend: X11 via `wmctrl` or `Xlib` (detect first), Wayland via
    `gdbus` to `org.gnome.Shell` where available.
  - macOS backend: AppleScript (`osascript -e 'tell application "Terminal" to
    activate'`) or Accessibility APIs.
  - Detection heuristic: also accept POSIX paths (`/usr/...`) for `cli.js`.

- **Session launcher.** Launch a new Claude Code session from a project tile
  or from the Manage dialog. Design decisions pending:
  - Unified dashboard (running + dormant tiles) vs. Manage-dialog-only launch.
  - Terminal host: default to Windows Terminal / macOS Terminal.app /
    `x-terminal-emulator` per platform, with a per-user override.
  - `+ Add project…` directory picker for new folders with no prior session.

- **Tests.** Add `pytest` covering `cwd_key`, `ProjectsConfig.set/get/delete`,
  `Session.color`/`display_label`, `_is_claude_process`. No UI tests yet.

- **README.md** with install steps, a screenshot, Windows-only note (until
  cross-platform lands), config-file location, and keyboard shortcuts.

## Nice-to-have

- **Diff-less refresh.** Tile state diff is already skipped when signatures
  match, but individual tile updates still call `pack_forget` + `pack` on
  conditionally-shown widgets, which can cause brief reflow. Track pack
  state explicitly to avoid unnecessary reflows.

- **PNG icon support** (not just emoji). Requires Pillow or careful
  `tk.PhotoImage` handling; keep emoji as the fast path.

- **Keyboard accessibility.** Make tiles focusable with Tab; bind `<Return>`
  to focus the terminal; bind a key (e.g., `Menu` / `Shift+F10`) to open the
  context menu without a mouse.

- **EnumWindows caching.** A single `EnumWindows` per refresh cycle with a
  PID→hwnd map, instead of re-enumerating for every parent in the chain.

- **Multi-session grouping.** When a single cwd has ≥N sessions, consider
  collapsing into one tile with a count badge and a submenu. Current
  per-session tiles with `↳ title` differentiation are fine up to a few.

## Deferred / parked

- GitHub release. Waiting on: tests, README, cross-platform support, and a
  round of polish. No date — user-driven.
