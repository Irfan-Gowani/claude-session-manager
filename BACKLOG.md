# Backlog

Tracked work that hasn't been started. Items get removed when shipped.
Keep this file tight — drop things that no longer matter rather than
accumulating stale notes.

## Known RTL limitations (call out in release notes)

These surfaced in the Phase 2 RTL visual inspection on 2026-05-04
and are tracked here rather than fixed before launch, per the
reviewer's escalation rule (scope-down: main window flips correctly;
specific issues tracked + mentioned in release notes).

- **Trailing neutral characters in mixed-script button labels render
  on the wrong visual edge in RTL locales.** Example: the Urdu
  translation of "Manage…" is `"انتظام…"` — logically Urdu word +
  ellipsis at the end. Tk's Label/Button widgets on Windows don't
  consistently apply the Unicode BIDI algorithm to short label
  strings, so the trailing "…" can render at the visual start of
  the RTL string (right side) instead of the visual end (left
  side). Affects "Manage…", "+ Add folder…", "Pick…", and similar
  labels with trailing punctuation in `ar`, `ur`, `fa`.

  **Why this isn't fixed at the code layer:** Tk doesn't expose a
  per-widget text-direction property for Label/Button. The fix is
  either (a) an RLM/LRE prefix in the translation strings, which
  is a translator-driven change, or (b) switching to ttk widgets
  with explicit BIDI handling, which would be a substantial UI
  framework change.

  **Translator workaround:** prepend U+200F (RIGHT-TO-LEFT MARK)
  to affected `.po` entries — e.g. `msgstr "‏انتظام…"`. The
  RLM forces the paragraph base direction to RTL, ensuring trailing
  neutrals render at the visual end of the string. Requires
  rebuilding catalogs via `python scripts/i18n_build.py`.

  **User-visible impact:** affected button labels look slightly
  off in RTL locales but remain readable and clickable. The actions
  themselves are unaffected.

## Pre-launch must-do (gates flipping the GitHub repo public)

These items came out of an external pre-launch review (May 2026 — see
`docs/reviewer_docs/cockpit_action_items.md` and
`docs/reviewer_docs/cockpit_followup.md` for the originals; decisions
captured in `docs/reviewer_docs/response_to_pre_launch_review.md` and
`response_to_followup.md`). Sweep 1 already shipped (commit
`74c4d12` — context-% thresholds, schema_version, trademark
disclaimer, gitea/IP sanitization).

Approximate ordering — RTL is the gating item; everything else is
small to medium.

- **Sweep 2 — OSS hygiene files** (~30 min). `CODE_OF_CONDUCT.md`
  (Contributor Covenant 2.1 verbatim, root), `.github/ISSUE_TEMPLATE/{bug_report,
  feature_request,translation}.md`, `.github/pull_request_template.md`.
  Standard public-repo expectations.

- **Sweep 3 — doc rewrites** (60-90 min). README major restructure: lead
  with hero screenshot, then "Why this exists" prose with LinkedIn
  reference, install block, headline features, link to `OVERVIEW.md`.
  `OVERVIEW.md` edits: promote multi-session disambiguation higher in
  headline-features, add explicit failure-mode example, replace terse
  Linux-removed line with explanation + contribution stance. Also
  refresh test counts (currently say 227 in README + this file; actual
  is 232 after Sweep 1).

- **Sweep 4 — Phase 2 RTL layout pass — GATING** (full day per
  reviewer-revised budget). Add `i18n.logical_side()` /
  `logical_anchor()` / `logical_justify()` helpers; rewrite ~60
  `pack(side=)` + ~30 `anchor=`/`justify=` callsites in
  `session_manager/ui.py`; container-level re-pack on LTR↔RTL transition.
  **Acceptance criterion:** manual visual inspection in Arabic, Urdu,
  and Farsi against the reviewer's checklist (mixed LTR content in RTL
  containers; directional icons; tooltip placement; menu anchoring;
  scrollbar positioning; dialog button order). **Escalation:** if
  visual inspection surfaces issues that would push beyond a full day,
  stop and escalate before continuing — the user explicitly does not
  want this decision made under launch pressure.

- **Sweep 5 — hero screenshot + i18n GIF** (user-driven, ~15-30 min
  of user time, **deferred to just before v0.1.0 tag**). Capture
  screenshot of 7+ tiles to `windows/assets/hero.png` (committed).
  Capture 5-10 sec screencast of language switching (ScreenToGif)
  to `windows/assets/i18n-live-switch.gif`, target under 2MB. Tell
  the agent when files are in place; agent embeds them in
  `windows/README.md` and adjusts gitignore. Held until just
  before tag so the captured UI matches the final v0.1.0 polish
  rather than mid-flight intermediate state — re-shooting after
  late-stage changes wastes user effort.

- **Sweep 6 — Anthropic branding policy verification** — DONE
  2026-05-06. Findings in `docs/reviewer_docs/anthropic_policy_check.md`.
  Policy text is stricter than the original Sweep-1 disclaimer
  alone addresses (pre-approval required, no nominative-use
  carveout in the published guidelines), but US Lanham Act
  nominative fair use doctrine likely covers descriptively-named
  community tools. Resolution: README disclaimer rewritten to
  invoke nominative-use framing explicitly (Option 2). Project
  name unchanged. CHANGELOG `[Unreleased]` `### Changed` entry
  records the disclaimer change.

- **Sweep 7 — long-translation + RTL dialog audit** (post-Sweep-4,
  ~30-60 min). Single pass: launch app in de/pl/id (long-translation)
  and ar/ur/fa (RTL); verify Edit / Manage / Removed / Scratchpad /
  IconPicker dialogs don't clip text and layout flips correctly.
  Issues found are either fixed in a hotfix commit (small, scoped) or
  deferred to BACKLOG with explicit "release notes mention" flag.

- **Re-enable the tenets enforcement Stop hook** (~30 sec, before
  Sweep 8). The hook at
  `~/.claude/hooks/tenets_enforcement_hook.py` was wired in
  `~/.claude/settings.json` but the `hooks.Stop` block was
  removed on 2026-05-04 because it was firing on benign
  categorical phrasing (false positives like "no ambiguity").
  Restore by adding back to `~/.claude/settings.json` (between
  `permissions` and the closing brace):
  ```json
  "hooks": { "Stop": [ { "matcher": "", "hooks": [
    { "type": "command",
      "command": "python C:/Users/Administrator/.claude/hooks/tenets_enforcement_hook.py" }
  ] } ] }
  ```
  Required before Sweep 8 so `/tenets` has the canonical-form
  enforcement gate active during the re-audit. The convention is
  also captured in the `feedback_audit_canonical_form.md` memory
  so it applies even when the hook is off, but the hook is the
  reliable gate.

- **Verify CI matrix on `phase-2-rtl`** (~2 min, blocked on tooling).
  GitHub Actions matrix (macos-latest + windows-latest × Python
  3.10/3.11/3.12/3.13 = 8 cells) was not confirmed green during the
  2026-05-06 verification sweep — `gh` CLI not installed locally and
  the repo is private so unauthenticated API calls don't work.
  Resolution paths: (a) eyeball
  https://github.com/Irfan-Gowani/claude-session-manager/actions?query=branch%3Aphase-2-rtl
  before merge to main; (b) install `gh` (`winget install GitHub.cli`)
  for programmatic check; (c) accept the gap — pre-commit hook + 273
  local tests cover everything except the cross-platform / cross-
  Python matrix dimensions. **Must close before merging
  `phase-2-rtl` → `main`.**

- **Sweep 8 — re-run `/tenets`** (~20 min). Re-audit on post-RTL HEAD.
  Each sub-skill must be invoked individually via the Skill tool —
  no mental audits. Findings reported in canonical form per
  `feedback_tenets_rigor.md` memory. **Done at HEAD `4f74303` on
  2026-05-04** — see CHANGELOG `[Unreleased]` for the resolution
  set; the 6 i18n findings broke out to their own item below.

- **i18n catalog catch-up** — DONE 2026-05-06. The 6 new keys
  flagged by the 2026-05-04 /i18n audit (install-banner
  description, "Install Claude Code" button, "Install: {url}"
  URL label, "Claude Code not found" messagebox title,
  pre-launch-validation messagebox body, and the rewritten
  Manage Remove prose) were added to `scripts/i18n_build.py`
  `SOURCE_STRINGS`, given Tier-1 translations across all 10
  Tier-1 languages (es/fr/it/de/ja/ko/zh_CN/pt_BR/ru/ar), and
  rebuilt via `python scripts/i18n_build.py`. The dead
  "Remove this project from the session_manager?" key was
  replaced with the live "Remove this project entry?" key
  in SOURCE_STRINGS and in the es/fr/de catalogs that had
  carried the old translation. Tier-3 langs (ur/fa/nl/pl/tr/
  id/vi/th/hi) continue to fall through to the English source
  for these strings, consistent with their existing coverage
  posture. 273 tests still pass.

- **Pre-tag cleanup** (~30 min, run AFTER merge to main, BEFORE
  Sweep 9 tag). Delete `BACKLOG.md` + `BUGS.md` from `main` per
  user's "no public BACKLOG/BUGS" stance; compress CHANGELOG
  `[Unreleased]` into a clean `## [0.1.0]` release-notes section;
  update README/OVERVIEW references that point at the deleted
  files (redirect to GitHub Issues).

  **Preservation strategy (decided 2026-05-06): Option A —
  pre-cleanup tag.** Right before the cleanup commit, tag the
  current state as `v0.1.0-pre-cleanup` (annotated). Push the
  tag to Gitea (`origin`) only — keeps it off the public GitHub
  releases page. Full BACKLOG/BUGS content stays recoverable via
  `git checkout v0.1.0-pre-cleanup -- BACKLOG.md BUGS.md` any
  time. Apply the same protection to any other content being
  excised from `main`.

- **Sweep 9 — tag `v0.1.0` + release notes** (~15 min). Move CHANGELOG
  `[Unreleased]` content under `## [0.1.0] — YYYY-MM-DD`; write release
  notes; create annotated tag `v0.1.0`; **user explicit go-ahead
  required before `git push github v0.1.0`**.

- **Phase 5 — Gitea sync** (~5 min, blocked on manual step). User
  manually renames Gitea repo `claude_session_manager` →
  `claude-session-manager` via web UI; agent then updates local
  `origin` URL and force-pushes to align Gitea with the rewritten
  history (path "(a)" was greenlit). Internal-only — Gitea must not
  appear in any public artifact per reviewer item 2 of the followup.

- **GitHub repo settings** (~2 min, before flipping public). Set the
  description: "Tkinter desktop app to manage Claude Code sessions
  across projects, with a 20-language UI." Add topics: `claude-code`,
  `tkinter`, `desktop-app`, `i18n`, `localization`, `session-manager`.

- **Send reviewer followup response** (user-driven). Draft is at
  `docs/reviewer_docs/response_to_followup.md` — addresses the
  reviewer's three followup items (audit timing, Gitea visibility,
  RTL budget). Pending user-side delivery to the reviewer.

## Near-term

- **Per-user terminal host override.** Launcher currently picks
  Windows Terminal with a `cmd` fallback. Add a user preference
  (global setting, not per-project) so folks who prefer
  PowerShell, Alacritty, or another host can pin their choice.
  Likely a small dropdown in a new Preferences dialog; stored in
  projects.json under the top-level `preferences` key.

- **Grow test coverage with each feature.** Foundation is in
  `windows/tests/` (258 tests, ~2s). Pure-logic UI helpers are
  covered; the Tk dialog/Tile/App layer and the Windows backend
  remain deliberately uncovered — add them via a guarded Tk-root
  fixture. Pre-commit hook (`.githooks/pre-commit`) enforces that
  the suite stays green; enable per-clone with
  `git config core.hooksPath .githooks`.

- **Dock the app as a sidebar.** Let the user pin the app to the
  left or right edge of the screen (instead of floating), with the Claude
  terminal filling the remaining space. A Preferences dropdown with
  `Float / Dock left / Dock right`. Saved under the same top-level
  `preferences` key in `projects.json` as the terminal-host override.

  Three levels of sophistication — start at the middle:

  1. **Simple** — resize the app to a fixed width (~300 px) and full
     screen height, position it flush to the chosen edge, optionally
     topmost. Terminal placement stays the user's responsibility. ~50 LOC
     per backend via `SetWindowPos` / equivalent.

  2. **Middle (recommended start)** — simple mode plus: on every "Focus
     window" and "Launch session here" action, also snap the target
     terminal to fill the opposite half of the screen. Uses the window
     handle we already track. Two small functions per backend. Doesn't
     reserve desktop space, so other maximized windows can still overlap
     if the user maximizes them.

  3. **Full** — register the app as a Windows AppBar
     (`SHAppBarMessage`) so the OS reserves a strip the way it does for
     the taskbar. Maximized windows automatically respect the reserve.
     About 200-300 LOC of Win32 on top, plus multi-monitor + DPI
     edge cases.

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

- **Multi-session grouping.** When a single cwd has ≥N sessions, consider
  collapsing into one tile with a count badge and a submenu. Current
  per-session tiles with `↳ title` differentiation are fine up to a few.

- **Phase 2: RTL layout pass.** Three Tier-1 RTL locales (Arabic, Urdu,
  Farsi) translate text correctly but the widget layout doesn't flip:
  `pack(side="left"/"right")` is hardcoded throughout `session_manager/ui.py`,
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

- **UI test harness — programmatic dialog walk + screenshot capture
  across locales.** Custom in-repo Python script that imports the
  app's dialog classes (EditDialog, ManageDialog, RemovedDialog,
  ScratchpadDialog, IconPicker), opens each programmatically in
  every supported locale, captures a Tk-window screenshot via
  `PIL.ImageGrab` per dialog × locale combination, and saves to
  `windows/audit_screenshots/<locale>/<dialog>.png`. Output then
  becomes manually-reviewable (one folder per locale, identical
  naming) and machine-comparable (regression diffs across commits).
  ~1 day of focused work. Value: catches RTL layout regressions
  and long-translation clipping without requiring the maintainer
  to walk the app by hand every release; valuable across the
  project's lifetime, especially when the Mac native app lands
  and we want side-by-side comparisons. Considered for the v0.1.0
  pre-launch RTL audit but rejected as overkill for one-shot use
  — manual audit is faster end-to-end. Re-evaluate after v0.1.0
  if regression testing becomes a maintenance burden.

- **Keyboard accessibility — accelerators.** Tab-focusable tiles
  exist via Tk default; no app-level keyboard accelerators yet.
  Bind `<Return>` on focused tile to focus its terminal; bind a
  context-menu key (`Menu` / `Shift+F10`) to open the tile menu
  without a mouse; consider standard Windows accelerators for
  Refresh (`Ctrl-R`), Manage (`Ctrl-M`), etc.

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
    "ssh_target": "user@192.0.2.50",
    "port": 22}, …]
  ```
  (`192.0.2.50` is a [RFC 5737](https://datatracker.ietf.org/doc/html/rfc5737)
  documentation-reserved address used as a placeholder.)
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
