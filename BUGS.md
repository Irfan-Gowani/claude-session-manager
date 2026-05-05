# Bug list

Open / un-diagnosed issues distinct from the planned work in
[BACKLOG.md](BACKLOG.md). When a bug is reproduced, document the repro
steps; when it's fixed, drop it from this file and reference the fixing
commit in the [CHANGELOG](CHANGELOG.md).

## Open

### Mac — second-tile-cannot-bring-focus
**Status:** Reported but un-diagnosed.
**Repro hint (per user report, 2026-04-30):** with two Claude sessions
running in different projects, one tile has the pid label and the
"Focus window" menu item; the other tile is dormant-looking and lacks
a pid. Clicking the second tile spawns a new claude session rather
than focusing the existing one — meaning the live `claude` process
in that project's cwd is not being unified with the tile.
**Possibilities (none confirmed):**
- macOS APFS firmlinks: `/Users/foo/proj` vs
  `/System/Volumes/Data/Users/foo/proj` resolved differently for the
  two tiles, so `cwd_key()` doesn't match. Mitigation:
  `os.path.realpath` in `cwd_key`, with a migration of existing
  saved keys.
- Refresh-timing race: the spawned `claude` process is started but
  hasn't fully initialized when the next refresh-tick fires.
- Terminal.app `cd && claude` chain failing: shell init didn't put
  `claude` on `PATH`, so the spawned terminal opens but no `claude`
  process actually starts.
**Diagnostic data needed:** `ps -axo pid,comm,args | grep -i claude`
output AFTER clicking the second tile, plus a screenshot of the
session_manager with both tiles visible at that moment. The
`scripts/diagnose_processes.py` helper run in the same state would
also help.

### Mac — right-click event verification incomplete
**Status:** Workaround shipped (commit `ec4d654`); user verification
of which event actually fires not yet confirmed.
**Workaround in place:** every tile widget binds `<Button-2>`,
`<Button-3>`, AND `<Control-Button-1>` to the context-menu handler.
At least one of these three should fire on every reasonable Mac
configuration. If none of them fire on a specific Mac, the user can
report which gestures they tried and we'll add the missing event.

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
