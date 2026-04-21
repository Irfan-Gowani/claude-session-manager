# Backlog

Tracked work that hasn't been started. Items get removed when shipped.
Keep this file tight — drop things that no longer matter rather than
accumulating stale notes.

## Near-term

- **Cross-platform support — Linux & macOS verification.** Package has been
  split into `switcher/backends/{windows,linux,macos}.py`. Windows backend
  is verified against a live environment; Linux (wmctrl/X11) and macOS
  (osascript/System Events) backends are implemented but **not yet tested
  on real systems**. Open work:
  - Test on a real X11 session (install `wmctrl`, run app, verify focus).
  - Test on Wayland (expected to degrade to no-op focus — confirm graceful
    behavior). Add a Wayland-specific path via `gdbus` where available.
  - Test on macOS against Terminal.app and iTerm2.
  - Per-tab focus on macOS is a follow-up (current backend activates the
    process, which brings its frontmost tab forward — fine for most cases).

- **Per-user terminal host override.** Launcher currently picks a sensible
  default per platform (Windows Terminal → cmd fallback on Windows; first
  of gnome-terminal/konsole/xfce4/x-terminal-emulator/xterm on Linux;
  Terminal.app via osascript on macOS). Add a user preference (global
  setting, not per-project) so folks who prefer iTerm2, Alacritty, or
  PowerShell over the defaults can pin their choice. Likely a small
  dropdown in a new Preferences dialog; store in projects.json under a
  top-level "preferences" key so it survives per-project edits.

- **Enable Gitea Actions + register a runner.** Workflow file
  `.gitea/workflows/test.yml` runs the pytest suite on Ubuntu. Requires
  (a) Actions enabled in Gitea site admin settings (Gitea ≥ 1.19),
  (b) at least one `act_runner` registered to the instance. Until that's
  done, pushes succeed but no CI job runs.

- **Grow test coverage with each feature.** Foundation is in `tests/`
  (60 tests, ~0.4s). UI tests (`switcher/ui.py`) and the Windows backend
  are deliberately uncovered — add them when cross-platform verification
  lands or when the UI logic grows more than trivial. Pre-commit hook
  (`.githooks/pre-commit`) enforces that the suite stays green; enable
  per-clone with `git config core.hooksPath .githooks`.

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

- **Cache PID→window map per refresh on Linux/macOS.** Current Linux/macOS
  backends spawn a subprocess (`wmctrl -l -p` or `osascript`) for each parent
  in the walk chain. With 5-10 sessions and 3-4 parents each, macOS can
  pay 100-200 ms × 30-40 invocations per refresh = multi-second refresh
  latency. Call once, parse into a `{pid: (handle, title)}` dict per refresh,
  reuse across the parent walk. Mirrors the Windows-side EnumWindows caching
  work above and makes the backend `Backend.find_window_for_pid` effectively
  a dict lookup after the first call per cycle.

- **Multi-session grouping.** When a single cwd has ≥N sessions, consider
  collapsing into one tile with a count badge and a submenu. Current
  per-session tiles with `↳ title` differentiation are fine up to a few.

## Deferred / parked

- GitHub release. Waiting on: tests, README, cross-platform support, and a
  round of polish. No date — user-driven.
