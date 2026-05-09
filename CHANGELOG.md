# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-05-08

First public release.

### Added
- **Localized UI in 20 languages with live in-place switching.**
  Built on `gettext` + Babel: en, es, fr, it, de, ja, ko, zh_CN,
  pt_BR, ru, ar, ur, fa, nl, pl, tr, id, vi, th, hi. Switch via
  Manage → Language; the entire UI re-translates without restart.
  Locale-aware date / number / percent formatting. RTL-direction
  detection (Arabic, Urdu, Farsi).
- **Direction-aware (RTL) layout.** Every
  `pack(side="left"/"right")`, `anchor=`, and `justify=` callsite
  in `session_manager/ui.py` routes through `i18n.logical_side()` /
  `logical_anchor()` / `logical_justify()` helpers that resolve to
  physical values per the active locale's text direction.
  Container-level repack on LTR↔RTL transitions via
  `i18n.repack_on_direction_flip()` — Tile frames, header rows,
  opts row, and the install banner all flip their children's pack
  sides automatically when the user switches between an LTR and an
  RTL locale. Tk's per-widget BIDI on Windows is partial (works on
  Button + Entry, fails on Checkbutton + multi-word Label); we
  work around the gap by decomposing the opts-row checkboxes into
  Frame[Checkbutton(no text) + Label] and applying a word-order
  reversal to the Label text in RTL locales (`configure_tr_bidi` +
  `_rtl_word_reverse`). Tk's per-word Arabic shaping handles
  individual word glyphs correctly; only multi-word reordering
  needed the workaround. Known limitation: trailing neutrals in
  mixed-script Tk text rendering can appear at the wrong visual
  edge in some widgets.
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
- **Multi-session disambiguation.** Project-level coordinated
  jsonl resolution so two pids in the same project no longer
  alias to the same context %.
- **"Fit height" checkbox on the main window** — auto-resizes
  vertically to show every tile up to the monitor's work-area
  height.
- `preferences` top-level key in `projects.json` for app-level
  settings (currently only `locale`).
- Apache 2.0 LICENSE.
- README.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md,
  TRANSLATIONS.md.
- `pyproject.toml` with full `[project]` metadata: dependencies
  (`psutil`, `babel`, `pywin32`), `[project.scripts]` entry
  point (`claude-session-manager`), classifiers for all 20
  supported locales.
- `.github/workflows/test.yml` GitHub Actions CI matrix:
  windows-latest × Python 3.10 / 3.11 / 3.12 / 3.13.

### Changed
- **All 19 supported languages carry the full string surface** —
  every supported locale is first-class with no fallthrough to
  English for low-traffic strings.
- **Install banner names both "not installed" and "not on PATH"
  causes.** *"Couldn't find the Claude Code CLI (`claude`).
  Either it isn't installed yet, or it's installed but not on
  your PATH …"* Translated across all 19 supported locales.
- **Repo structured as a Windows / Mac multi-app layout.** The
  Python Tk codebase lives at `windows/` (session_manager,
  scripts, tests, pyproject.toml, claude_session_manager.py,
  README). A `mac/` placeholder reserves space for a future
  native Mac app (Swift/SwiftUI), and a top-level `locales/`
  directory hosts the shared single-source-of-truth at
  `locales/source/strings.py` plus per-platform built catalogs
  under `locales/build/<platform>/`. The Windows app's i18n
  build script (`windows/scripts/i18n_build.py`) is a thin
  orchestrator that imports the master and writes to
  `locales/build/windows/`. Top-level `README.md` documents the
  multi-app structure; `windows/README.md` carries the Windows-
  specific install/usage prose.
- **README trademark disclaimer invokes nominative-fair-use
  doctrine explicitly.** Names "Claude" and "Claude Code" as
  trademarks of Anthropic, PBC and characterizes their use here
  as descriptive (nominative) — naming what the tool works with,
  not branding the project as Claude-affiliated.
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
- `_apply_fit_height` includes the install banner's height in
  its desired-window-height calculation when the banner is
  present.
- **Context-% color tiers aligned to the 60% / 75% budget
  heuristic.** Threshold for the red "end soon" tier moved from
  81→76; amber "wrap up small tasks" tier now spans 61–75 (was
  61–80). Green / dark-red tiers unchanged. Surface
  clarification: green = safe for new work, amber = wrap up,
  red = end soon, dark red = full.
- **`projects.json` carries a `schema_version: 1` key.**
  Migration handshake for future schema changes. Pre-versioning
  installs (no key) are read as v1 silently — no data loss, no
  user action required.
- Header laid out across two rows — title + fish on row 1, action
  buttons (📝 Scratchpad / + Add folder… / Manage… / Refresh) on
  row 2 — so longer translations don't clip the buttons off-
  screen.
- **Entry-point file and per-user config directory renamed** from
  `claude_switcher.py` → `claude_session_manager.py` and
  `claude_switcher/` → `claude_session_manager/`. On first launch
  after upgrading, `_config_dir()` automatically renames the
  legacy directory in place so existing `projects.json` /
  `removed.jsonl` / `scratchpad.md` carry over without manual
  intervention.
- Tile right-click is now bound to `<Button-2>`, `<Button-3>`,
  AND `<Control-Button-1>` so the context menu opens regardless
  of platform / mouse / Tcl-Tk version.
- "Shared scratchpad" relabeled "Scratchpad" everywhere (UI,
  README, translation catalogs) — the cross-session sharing
  semantics that justified the "Shared" qualifier are gone.

### Fixed
- **Manage Remove crash** (`TypeError: t() got multiple values
  for argument 'key'`). The `t()` translation helper has
  signature `t(key, **fmt_args)`; the Remove confirmation passed
  `key=key` as a format kwarg, conflicting with the positional
  `key` parameter. Renamed the placeholder to `{path}`.
- **Empty-tile-area when launching with an RTL locale saved as
  preference.** `canvas.create_window((0, 0), anchor=...)`
  calls had been routed through `logical_anchor("nw")` which
  resolved to `"ne"` in RTL — anchoring the embedded
  list_frame's NE corner at canvas-coord (0,0), placing the
  frame entirely offscreen-left. Reverted those three callsites
  to literal `anchor="nw"` since they're geometric not text-
  directional.
- **Tile color swatch stuck on wrong edge after locale switch.**
  `Tile.frame` (outer container holding swatch + body) wasn't
  registered for direction flip; switching between LTR and RTL
  flipped the title row but left the swatch on its original
  side. Registered `Tile.frame` so the swatch repositions to
  the leading edge for the new direction.
- **Banner pady-tuple TclError on app start.** Tk widget
  constructors only accept single-int padx/pady; tuples are
  pack/grid/place-only. Moved tuple pady values from the Label
  constructor to its `pack()` call.
- `removed.jsonl` is capped to the most recent 500 records via
  atomic-rewrite on each removal — prevents unbounded growth
  over long-running installs.
- `_context_cache` (jsonl-mtime → state cache) switched from
  unbounded module-global dict to OrderedDict-backed LRU with
  cap 256, evicting oldest on overflow.
- "Show hidden" and "Fit height" Checkbuttons expose a visible
  keyboard-focus ring (WCAG SC 2.4.7) — `highlightthickness=1`
  + `highlightcolor=FG_FOCUS`.
