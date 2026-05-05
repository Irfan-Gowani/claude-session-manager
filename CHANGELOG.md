# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Project-level coordinated jsonl resolution so two pids in the same
  project no longer alias to the same context %.
- "Fit height" checkbox on the main window — auto-resizes vertically to
  show every tile up to the monitor's work-area height.
- Internationalization (i18n) infrastructure built on `gettext` + Babel:
  20 supported locales (en, es, fr, it, de, ja, ko, zh_CN, pt_BR, ru,
  ar, ur, fa, nl, pl, tr, id, vi, th, hi). Live language switching from
  the Manage dialog. Locale-aware date / number / percent formatting.
  RTL-direction detection (Arabic, Urdu, Farsi).
- `preferences` top-level key in `projects.json` for app-level settings
  (currently only `locale`).
- Apache 2.0 LICENSE.
- README.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md,
  TRANSLATIONS.md.
- `pyproject.toml` with full `[project]` metadata: dependencies
  (`psutil`, `babel`, `pywin32; sys_platform == 'win32'`),
  `[project.scripts]` entry point (`claude-session-manager`), classifiers
  for all 20 supported locales and target operating systems.
- `.github/workflows/test.yml` GitHub Actions CI matrix:
  macos-latest + windows-latest × Python 3.10 / 3.11 / 3.12 / 3.13
  (8 cells).
- `scripts/diagnose_processes.py` for cross-platform detection
  diagnosis — walks `psutil.process_iter()` and reports every
  claude-named process plus what `_is_claude_process` decides.

### Changed
- **Context-% color tiers aligned to the 60% / 75% budget heuristic.**
  Threshold for the red "end soon" tier moved from 81→76; amber "wrap
  up small tasks" tier now spans 61–75 (was 61–80). Green / dark-red
  tiers unchanged. Surface clarification: green = safe for new work,
  amber = wrap up, red = end soon, dark red = full.
- **`projects.json` carries a `schema_version: 1` key.** Migration
  handshake for future schema changes. Pre-versioning installs (no
  key) are read as v1 silently — no data loss, no user action required.
- `session_status` and `last_assistant_text` factored into
  `*_for_jsonl` variants so `scan_sessions` can resolve jsonls per
  project once and reuse the result.
- Stage A + B test coverage growth: pure-logic UI helpers
  (`_fmt_ago`, `_fmt_date`, `_label_fg`, `_context_pct_color`,
  `_activity_dot_color`) now have unit tests.
- Header laid out across two rows — title + fish on row 1, action
  buttons (📝 Scratchpad / + Add folder… / Manage… / Refresh) on
  row 2 — so longer translations don't clip the buttons off-screen.
- **Internal package renamed: `switcher` → `session_manager`.** Legacy
  name dated from when the project was called "Claude Code terminal
  switcher" — now matches the product identity. `from session_manager
  import …` everywhere; PyPI distribution name and CLI entry-point
  unchanged (`claude-session-manager`).
- Entry-point file renamed from `claude_switcher.py` to
  `claude_session_manager.py` to match the project name.
- Per-user config directory renamed from `claude_switcher/` to
  `claude_session_manager/`. On first launch after upgrading,
  `_config_dir()` automatically renames the legacy directory in
  place so existing `projects.json` / `removed.jsonl` /
  `scratchpad.md` carry over without manual intervention.
- macOS detection: `_is_claude_process` now matches Claude binaries
  whose kernel `comm` is the version string (e.g. `2.1.126`) by
  also checking `argv[0]` basename against
  `{claude, claude.exe, claude-code, claude-code.exe}`.
- macOS focus path: `MacOSBackend.find_window_for_pid` walks the
  parent chain via psutil to locate the hosting terminal app
  (Terminal, iTerm2, Alacritty, kitty, WezTerm, Hyper, Tabby, Warp,
  Ghostty); `MacOSBackend.focus_window` activates by app name via
  `tell application <name> to activate` — no Accessibility
  permission required.
- Tile right-click is now bound to `<Button-2>`, `<Button-3>`, AND
  `<Control-Button-1>` so the context menu opens regardless of
  platform / mouse / Tcl-Tk version.
- "Shared scratchpad" relabeled "Scratchpad" everywhere (UI,
  README, translation catalogs) — the cross-session sharing
  semantics that justified the "Shared" qualifier are gone.

### Security
- macOS AppleScript injection hardening: `MacOSBackend.focus_window`
  now strips ASCII control characters (newline / tab / NUL / etc.)
  from the psutil-reported app name before embedding it in the
  `tell application "<name>"` script. Closes a theoretical
  injection vector where a maliciously-named process could
  terminate the AppleScript string and inject additional statements.

### Fixed (perf)
- `removed.jsonl` is now capped to the most recent 500 records via
  atomic-rewrite on each removal — prevents unbounded growth over
  long-running installs.
- `_context_cache` (jsonl-mtime → state cache) switched from
  unbounded module-global dict to OrderedDict-backed LRU with cap
  256, evicting oldest on overflow.

### Fixed (a11y)
- "Show hidden" and "Fit height" Checkbuttons now expose a visible
  keyboard-focus ring (WCAG SC 2.4.7) — `highlightthickness=1` +
  `highlightcolor=FG_FOCUS`. Pattern reusable across the remaining
  Buttons/Checkbuttons; full sweep is in BACKLOG.

### Removed
- **Linux/X11 backend dropped.** Project is now Windows + macOS only,
  both as co-equal first-class targets. `session_manager/backends/linux.py`,
  the `wmctrl`/X11 code path, the Linux fallback in `_config_dir`, the
  `ubuntu-latest` CI cells, and the Linux-related classifiers in
  `pyproject.toml` are all removed. Running on Linux now raises
  `NotImplementedError` from `get_backend` and `_config_dir` rather
  than silently degrading.
- "Append last response → Scratchpad" tile-menu item and its supporting
  `App.append_to_scratchpad` and `ScratchpadDialog.append_block`.
- "Sharing with…" tile-menu item, the `SharingPicker` and `BridgeDialog`
  classes, and the backend `send_to_terminal` and
  `arrange_side_by_side` primitives. The feature is parked; expect it
  back in a future release.
- `last_assistant_text` and `last_assistant_text_for_jsonl` from
  `session_manager.config` (no remaining callers after Sharing was removed).
