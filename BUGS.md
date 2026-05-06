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

## Closed (referenced for history)

For the bug fixes that have already shipped, see the `### Removed` and
`### Changed` sections of [CHANGELOG.md](CHANGELOG.md). Notably:

- **CTA multi-session context-% aliasing** — fixed by
  project-coordinated jsonl resolution in commit `48a5b99`.
- **Header buttons clip off the right edge in narrow windows /
  long-translation locales** — fixed by splitting title and buttons
  across two rows in commit `2e12be2`.

The two macOS-specific Won't-fix entries previously listed here
(second-tile-cannot-bring-focus, right-click event verification)
were retired when macOS support was dropped from the Python
codebase. The future native Mac app under `mac/` will have its
own bug-tracking surface; those particular issues are moot for
this repo's Windows app.
