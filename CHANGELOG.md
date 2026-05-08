# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- **Tier-3 retroactive translation catch-up — all 19 supported
  languages now carry the full string surface.** The previous
  posture distinguished Tier-1 (full ~95-string coverage) from
  Tier-3 (~40 most-visible strings, rest fell through to
  English). Posture (ii) — "all languages should be treated as
  equal" — replaces this with full coverage for every supported
  locale. ~405 translations authored across nl/pl/tr/id/vi/th/
  hi/ur/fa to fill the gap. CONTRIBUTING.md, TRANSLATIONS.md,
  PR + issue templates, OVERVIEW.md "honest weak spots", and
  windows/README.md i18n section all updated to drop the
  Tier-1/Tier-3 framing.
- **Install banner wording — both "not installed" and "not on
  PATH" causes named.** The banner previously said only "wasn't
  found on your system," which was misleading when Claude Code
  was installed but not on PATH (a real case from a user's no-
  Claude testing machine: install succeeded, but the binary's
  directory wasn't on PATH so the banner persisted). New wording:
  *"Couldn't find the Claude Code CLI (`claude`). Either it isn't
  installed yet, or it's installed but not on your PATH …"*
  Translated across all 19 supported locales (no Tier-3
  fallthrough for this string).
- **Repo restructured to a Windows / Mac multi-app layout.** The
  Python Tk codebase moved to `windows/` (session_manager,
  scripts, tests, pyproject.toml, claude_session_manager.py,
  README). A `mac/` placeholder reserves space for a future
  native Mac app (Swift/SwiftUI), and a top-level `locales/`
  directory now hosts the shared single-source-of-truth at
  `locales/source/strings.py` plus per-platform built catalogs
  under `locales/build/<platform>/`. The Windows app's i18n
  build script (`windows/scripts/i18n_build.py`) is now a thin
  orchestrator that imports the master and writes to
  `locales/build/windows/`. Top-level `README.md` documents the
  multi-app structure; `windows/README.md` carries the Windows-
  specific install/usage prose.

### Removed
- **macOS support dropped from this Python codebase.** The
  Tkinter form factor differs enough between Windows and Mac
  that delivering a quality Mac experience requires a separate
  native app, not a port of the Tk code. `session_manager/
  backends/macos.py`, the `darwin` branches in
  `config.py` / `detection.py` / `backends/__init__.py`, the
  `macos-latest` CI cell, the `Operating System :: MacOS :: MacOS X`
  classifier, and the 15-test `TestMacOSBackend` suite are all
  removed. The Mac app is planned as a separate Swift/SwiftUI
  project under `mac/` — see `mac/README.md`. Translations
  remain shared via the master at `locales/source/`.

### Added
- **i18n catalog catch-up — 6 new keys translated across Tier-1.**
  Install-banner description, "Install Claude Code" button,
  "Install: {url}" URL label, "Claude Code not found"
  messagebox title, pre-launch-validation messagebox body, and
  the rewritten Manage Remove prose are now in
  `scripts/i18n_build.py` `SOURCE_STRINGS` with translations
  in all 10 Tier-1 languages (es/fr/it/de/ja/ko/zh_CN/pt_BR/
  ru/ar). The dead "Remove this project from the
  session_manager?" key is replaced. All 19 catalogs rebuilt
  via `python scripts/i18n_build.py`. Tier-3 languages
  continue to fall through to English for these strings,
  consistent with their existing coverage posture.
- **Phase 2 RTL layout pass.** Direction-aware layout: every
  `pack(side="left"/"right")`, `anchor=` (w/e/nw/ne/sw/se), and
  `justify=` (left/right) callsite in `session_manager/ui.py` now
  routes through `i18n.logical_side()` / `logical_anchor()` /
  `logical_justify()` helpers that resolve to physical values
  per the active locale's text direction. Container-level repack
  on LTR↔RTL transitions via `i18n.repack_on_direction_flip()` —
  Tile frames, header rows, opts row, and the install banner all
  flip their children's pack sides automatically when the user
  switches between an LTR and an RTL locale. Tk's per-widget
  BIDI on Windows is partial (works on Button + Entry, fails on
  Checkbutton + multi-word Label); we work around the gap by
  decomposing the opts-row checkboxes into Frame[Checkbutton(no
  text) + Label] and applying a word-order reversal to the Label
  text in RTL locales (`configure_tr_bidi` + `_rtl_word_reverse`).
  Tk's per-word Arabic shaping handles individual word glyphs
  correctly; only multi-word reordering needed the workaround.
  Known limitation logged as a release-notes item: trailing
  neutrals in mixed-script Tk text rendering can appear at the
  wrong visual edge in some widgets.
- **Claude Code installation detection.** `claude_installed()` in
  `session_manager.detection` runs `shutil.which()` plus a
  `subprocess.run([..., "--version"])` to verify the binary
  actually works (catches stubs and partial-uninstall leftovers).
  At app startup, if Claude Code isn't found, a persistent banner
  appears just below the status row with description, an
  "Install Claude Code" button (opens
  https://www.anthropic.com/claude-code in the default browser),
  and the URL plainly visible for copy. Pre-launch validation in
  `App.launch_session` and `App.add_folder` shows a messagebox
  with the install link before attempting a session start that
  would fail in the spawned terminal.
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
- **README trademark disclaimer strengthened** to invoke the
  nominative-fair-use doctrine explicitly. Replaces the generic
  "not affiliated with Anthropic" wording from Sweep 1 with
  language that names "Claude" and "Claude Code" as trademarks of
  Anthropic, PBC and characterizes their use here as descriptive
  (nominative) — naming what the tool works with, not branding
  the project as Claude-affiliated. Strengthens the
  no-implied-endorsement defense without changing the project
  name. Outcome of Sweep 6 policy verification
  (`docs/reviewer_docs/anthropic_policy_check.md`).
- **Opts-row checkboxes refactored** to
  `Frame[tk.Checkbutton(no text) + tk.Label(text)]`. Indicator
  position is now packed independently of the text so it follows
  the locale's reading direction (left in LTR, right in RTL via
  `logical_side()`). Clicking the Label invokes the Checkbutton,
  preserving the toggle UX. `fg=FG` set on the inner Checkbutton
  so the check mark is visible against the dark indicator
  background.
- **Install banner stacks vertically** — description, button row,
  install URL — so the button never clips on narrow windows or
  with longer-translation locales. Banner message reflows on
  window resize via `<Configure>` binding (`wraplength` updated
  to track actual width).
- `_apply_fit_height` now includes the install banner's height
  in its desired-window-height calculation when the banner is
  present.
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

### Fixed
- **Manage Remove crash** (`TypeError: t() got multiple values for
  argument 'key'`). The `t()` translation helper has signature
  `t(key, **fmt_args)`; the Remove confirmation passed `key=key`
  as a format kwarg, conflicting with the positional `key`
  parameter. Renamed the placeholder to `{path}`. Pre-existing
  bug; surfaced when the Manage Remove flow was finally exercised
  in a no-Claude testing scenario.
- **Empty-tile-area when launching with an RTL locale** saved as
  preference. `canvas.create_window((0, 0), anchor=...)` calls
  had been routed through `logical_anchor("nw")` which resolved
  to `"ne"` in RTL — anchoring the embedded list_frame's NE
  corner at canvas-coord (0,0), placing the frame entirely
  offscreen-left. Reverted those three callsites to literal
  `anchor="nw"` since they're geometric not text-directional.
- **Tile color swatch stuck on wrong edge after locale switch.**
  `Tile.frame` (outer container holding swatch + body) wasn't
  registered for direction flip; switching between LTR and RTL
  flipped the title row but left the swatch on its original side.
  Registered `Tile.frame` so the swatch repositions to the
  leading edge for the new direction.
- **Banner pady-tuple TclError on app start.** Tk widget
  constructors only accept single-int padx/pady; tuples are
  pack/grid/place-only. Moved tuple pady values from the Label
  constructor to its `pack()` call.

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
