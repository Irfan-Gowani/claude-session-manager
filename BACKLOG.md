# Backlog

Tracked work that hasn't been started. Items get removed when shipped.
Keep this file tight — drop things that no longer matter rather than
accumulating stale notes.

## Near-term

- **Cross-platform support — Linux verification.** Package is split into
  `switcher/backends/{windows,linux,macos}.py`. Windows is verified against
  a live environment; the Linux backend (wmctrl/X11) is implemented but
  **not yet tested on a real system**. Open work:
  - Test on a real X11 session (install `wmctrl`, run app, verify focus).
  - Test on Wayland (expected to degrade to no-op focus — confirm graceful
    behavior). Add a Wayland-specific path via `gdbus` where available.

- **Per-user terminal host override.** Launcher currently picks a sensible
  default per platform (Windows Terminal → cmd fallback on Windows; first
  of gnome-terminal/konsole/xfce4/x-terminal-emulator/xterm on Linux). Add
  a user preference (global setting, not per-project) so folks who prefer
  iTerm2, Alacritty, or PowerShell over the defaults can pin their choice.
  Likely a small dropdown in a new Preferences dialog; stored in
  projects.json under the top-level `preferences` key.

- **Grow test coverage with each feature.** Foundation is in `tests/`
  (238 tests, ~1.6s). Pure-logic UI helpers are covered; the Tk dialog/
  Tile/App layer and the Windows backend remain deliberately uncovered —
  add them when cross-platform verification lands or via a guarded Tk-
  root fixture. Pre-commit hook (`.githooks/pre-commit`) enforces that
  the suite stays green; enable per-clone with
  `git config core.hooksPath .githooks`.

- **Dock the switcher as a sidebar.** Let the user pin the switcher to the
  left or right edge of the screen (instead of floating), with the Claude
  terminal filling the remaining space. A Preferences dropdown with
  `Float / Dock left / Dock right`. Saved under the same top-level
  `preferences` key in `projects.json` as the terminal-host override.

  Three levels of sophistication — start at the middle:

  1. **Simple** — resize the switcher to a fixed width (~300 px) and full
     screen height, position it flush to the chosen edge, optionally
     topmost. Terminal placement stays the user's responsibility. ~50 LOC
     per backend via `SetWindowPos` / equivalent.

  2. **Middle (recommended start)** — simple mode plus: on every "Focus
     window" and "Launch session here" action, also snap the target
     terminal to fill the opposite half of the screen. Uses the window
     handle we already track. Cross-platform-friendly (three small
     functions in each backend). Doesn't reserve desktop space, so other
     maximized windows can still overlap if the user maximizes them.

  3. **Full** — register the switcher as a Windows AppBar
     (`SHAppBarMessage`) so the OS reserves a strip the way it does for
     the taskbar. Maximized windows automatically respect the reserve.
     Windows-only; Linux's equivalent is `_NET_WM_STRUT_PARTIAL` on X11,
     and macOS has no direct analog (would need NSWindow-level hacks).
     About 200-300 LOC of Win32 on top, plus multi-monitor + DPI edge
     cases.

  Open design questions:
    - Should per-tile Focus always re-snap the terminal, or only when
      the user toggles docked mode? (Default: always, while docked.)
    - Multi-monitor: dock to primary only, or ask which monitor?
    - On dock change, should the app remember the previous floating
      size/position so "back to float" restores it cleanly?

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

- **Cache PID→window map per refresh on Linux.** macOS now uses a
  psutil-only parent walk (no subprocess) — see
  `switcher/backends/macos.py`. Linux still spawns `wmctrl -l -p` per
  parent in the walk chain via `find_window_for_pid`. Call once per
  refresh, parse into a `{pid: (handle, title)}` dict, reuse across
  the parent walk.

- **Multi-session grouping.** When a single cwd has ≥N sessions, consider
  collapsing into one tile with a count badge and a submenu. Current
  per-session tiles with `↳ title` differentiation are fine up to a few.

- **Phase 2: RTL layout pass.** Three Tier-1 RTL locales (Arabic, Urdu,
  Farsi) translate text correctly but the widget layout doesn't flip:
  `pack(side="left"/"right")` is hardcoded throughout `switcher/ui.py`,
  and `anchor=`/`justify=` likewise don't honor `text_direction()`.
  Plan: add `i18n.logical_side()` / `logical_anchor()` /
  `logical_justify()` helpers that resolve to physical values based on
  the active locale's text direction, and rewrite ~60 pack callsites
  + ~30 anchor/justify callsites in `ui.py`. Containers should re-pack
  their children when locale changes between LTR↔RTL (extends the
  i18n widget registry). ~3-4 hours of focused work. RTL exemplar in
  the README is a stated project differentiator, so this is a
  release-quality must.

- **Complete keyboard-focus indicator sweep.** Initial pattern is in
  place (FG_FOCUS constant + `highlightthickness=1` /
  `highlightbackground=BG` / `highlightcolor=FG_FOCUS` on the
  opts-row Checkbuttons; commit f1d5b30). Full sweep across the
  remaining ~30 Buttons/Checkbuttons in EditDialog, IconPicker,
  RemovedDialog, ScratchpadDialog, ManageDialog, and the App header
  buttons is deferred. WCAG SC 2.4.7 (Focus Visible).

- **Keyboard accessibility — accelerators.** Tab-focusable tiles
  exist via Tk default; no app-level keyboard accelerators yet.
  Bind `<Return>` on focused tile to focus its terminal; bind a
  context-menu key (e.g. `Menu` / `Shift+F10`) to open the tile menu
  without a mouse; consider standard mac/win accelerators for
  Refresh (`Cmd-R`/`Ctrl-R`), Manage (`Cmd-M`), etc.

- **i18n catalog cleanup.** `scripts/i18n_build.py` has ~220 dead
  per-language `T[lang]` entries for keys removed from
  `SOURCE_STRINGS` (Sharing/Bridge messageboxes, Append-last-response
  variants, the original "Shared scratchpad" pre-rename). The build
  script ignores them at runtime (only emits keys present in
  `SOURCE_STRINGS`), so this is pure code hygiene. Scripted prune is
  the cleanest approach.

- **OSS boilerplate files.** For the GitHub release: `CODE_OF_CONDUCT.md`
  (Contributor Covenant 2.1), `.github/ISSUE_TEMPLATE/{bug_report,
  feature_request,translation}.md`, `.github/pull_request_template.md`.
  All shells of standard templates with project-specific content
  (translation contributions get their own dedicated template).

- **Long-translation dialog audit.** Internal dialogs (Edit, Manage,
  Removed, Scratchpad) use fixed-width containers (`wraplength=` /
  `geometry("WxH")`). Verify they render cleanly with the
  longest-text supported locales (German, Polish, Indonesian) and
  adjust where strings clip.

- **Diff-less refresh.** Tile state diff is already skipped when
  signatures match, but individual tile updates still call
  `pack_forget` + `pack` on conditionally-shown widgets, which can
  cause brief reflow. Track pack state explicitly to avoid
  unnecessary reflows.

- **Windows EnumWindows caching.** A single `EnumWindows` per refresh
  cycle with a PID→hwnd map, instead of re-enumerating for every
  parent in the chain.

- **(Optional) Enable Gitea Actions + register a runner.** Workflow file
  `.gitea/workflows/test.yml` runs the pytest suite on Ubuntu on push.
  Requires (a) Actions enabled in Gitea site admin settings (Gitea ≥ 1.19),
  (b) at least one `act_runner` registered to the instance. Optional
  because GitHub Actions is now wired up at `.github/workflows/test.yml`
  and the pre-commit hook runs pytest locally on every commit.

## Deferred / parked

- **Networked sessions — monitor and launch Claude across multiple machines.**
  Surface Claude sessions running on remote hosts alongside local ones.
  Core idea: each configured host runs a small inspector script over SSH
  (`ssh host python3 -c '<inspector>'`) that returns JSON per session
  (pid, cwd, context_percent, window_title). Local sessions run the same
  inspector in-process. Results merge into a single tile list.

  Config shape (extend `projects.json` under a new top-level `hosts` key):
  ```
  [{"name": "build-box",
    "ssh_target": "irfan@192.168.1.50",
    "port": 22}, …]
  ```
  Host names must be strictly validated before interpolation into the
  ssh command line — injection surface otherwise.

  Per-tile actions:
    - Focus window           local only (can't raise a remote window)
    - Launch / Resume         both — local opens a terminal; remote opens
                              a local terminal that SSHes, then runs
                              `claude` / `claude --resume`
    - Open folder             local only (unless UNC / sftp wired up later)
    - Context %               both (remote reads its own `~/.claude/...`)
    - Kill orphan             both (`ssh host kill <pid>` for remote)

  Visual: remote tiles carry a `[hostname]` badge and a distinct accent
  (maybe a small network icon in place of the fish on each tile).

  Transport: SSH with `ControlMaster auto` for connection multiplexing
  keeps per-tick latency under ~100 ms per host. Fallback to reconnect
  if the master socket is stale.

  Requirements on each remote host:
    - OpenSSH server reachable
    - Python 3 + `psutil` installed
    - Key-based auth from the local user's key to the remote account

  Known future extension: **same protocol can work over the public
  internet later** — swap the SSH transport for a WireGuard/Tailscale
  mesh, or ship a tiny HTTPS agent with token auth. The inspector
  script itself is transport-agnostic since it just prints JSON.

  Approximate effort: 3 focused commits + tests.
    1. Inspector protocol and local↔remote shared code path, with
       subprocess-based SSH transport.
    2. Host config UI (Preferences dialog), tile rendering for remote
       entries, state coloring per remote status.
    3. Remote-aware actions (Launch/Resume that SSH, kill orphan,
       context % via `ssh host cat ~/.claude/projects/<encoded>/*.jsonl`).

- **GitHub release.** Waiting on: tests, README, cross-platform support,
  and a round of polish. No date — user-driven.
