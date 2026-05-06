# Bug list

Open / un-diagnosed issues distinct from the planned work in
[BACKLOG.md](BACKLOG.md). When a bug is reproduced, document the repro
steps; when it's fixed, drop it from this file and reference the fixing
commit in the [CHANGELOG](CHANGELOG.md).

## Open

### Context indicator transiently blank / missing on tiles
**Status:** Reported but un-reproduced. User observed during a
pre-launch testing session (2026-05-04) that "for a few minutes
nothing was showing" for the per-tile context-window % indicator.
The state recovered without intervention.
**Likely suspects:**
- `session_status_for_jsonl` returning `None` when the JSONL
  read fails or the file is mid-write — in that case
  `context_percent` is `None` and the tile's `ctx_lbl` gets
  `pack_forget()` (see `Tile.update`). Could happen if Claude
  Code is rotating the JSONL mid-refresh.
- `_context_cache` (mtime-keyed LRU at cap 256) returning a
  stale `None` after a previous failed read, even after the
  file becomes readable again. The cache stores
  `(mtime, base)` and only re-reads when mtime changes; if a
  partial-write briefly exposed a non-parseable file at one
  mtime, the cached `None` might persist until the next mtime
  bump.
- The signature-comparison in `App.refresh` skipping a re-render
  when state actually did change (signature includes
  `context_percent` so this should fire, but worth verifying).
**To reproduce / diagnose:**
- Run with two or more Claude sessions, watch `ctx_lbl` over a
  few minutes; if it disappears, capture `~/.claude/sessions/<pid>.json`
  and the project's `*.jsonl` mtime + size at the moment.
- Add a temporary debug print inside `_read_last_state` and
  `session_status_for_jsonl` to log when they return `None` and
  what the cache state was at that moment.
**Severity:** Low. The display recovers automatically; nothing
broken on disk; doesn't block any user action. Gathering more
data on next reproduction is enough.

## Won't fix

The two macOS items below are accepted as-is. Defensive code paths
have already shipped; further investigation isn't on the roadmap.
If a Mac user hits either one, the workaround in each section
applies. Reopen if a clean reproduction or fresh diagnostic data
becomes available.

### Mac — second-tile-cannot-bring-focus
**Why won't fix:** Un-diagnosed; root cause indeterminate without
fresh diagnostic data, and the issue doesn't block any in-flight
release. The defensive code paths (`scripts/diagnose_processes.py`,
multi-session jsonl resolver in `resolve_jsonls_for_pids`) cover the
likely culprits in shipped form.
**Symptom (per user report, 2026-04-30):** with two Claude sessions
running in different projects, one tile has the pid label and the
"Focus window" menu item; the other tile is dormant-looking and
lacks a pid. Clicking the second tile spawns a new claude session
rather than focusing the existing one.
**Workaround:** focus the missing session manually via Cmd-Tab or
the terminal app's window menu.
**To reopen:** attach `ps -axo pid,comm,args | grep -i claude` output
after clicking the broken tile, plus a `scripts/diagnose_processes.py`
run in the same state.

### Mac — right-click event verification incomplete
**Why won't fix:** Defensive multi-bind workaround in commit
`ec4d654` covers the realistic event surface — every tile widget
binds `<Button-2>`, `<Button-3>`, AND `<Control-Button-1>` to the
context-menu handler. At least one of the three fires on every
reasonable Mac configuration.
**Workaround:** none needed in normal use.
**To reopen:** if a specific Mac configuration emits a different
event, attach the exact gesture + the Tcl-Tk version (`tclsh -c
'puts [info patchlevel]'`).

## Closed (referenced for history)

For the bug fixes that have already shipped, see the `### Removed` and
`### Changed` sections of [CHANGELOG.md](CHANGELOG.md). Notably:

- **CTA multi-session context-% aliasing** — fixed by
  project-coordinated jsonl resolution in commit `48a5b99`.
- **macOS detection failure** (claude binary's kernel comm reports
  the version string instead of "claude") — fixed by argv[0]-basename
  matching in commit `8671532`.
- **macOS UI freezes for ~1-2 s every refresh tick** (osascript
  parent-walk per session) — fixed by switching to a psutil-only
  parent walk + activate-by-name in commit `5c2420d`.
- **Header buttons clip off the right edge in narrow windows /
  long-translation locales** — fixed by splitting title and buttons
  across two rows in commit `2e12be2`.
