# Claude Session Manager — Project Overview (Windows app)

A reviewer-oriented summary of the Windows app. For the public-facing
description see [`windows/README.md`](windows/README.md); for the
active work queue see [BACKLOG.md](BACKLOG.md). The repo also has
space carved out for a future native Mac app under
[`mac/`](mac/) — see that directory's README for the plan.

By Irfan Gowani · Apache License 2.0 ·
[github.com/Irfan-Gowani/claude-session-manager](https://github.com/Irfan-Gowani/claude-session-manager)

---

## What it is

A Tkinter desktop application that watches your running
[Claude Code](https://www.anthropic.com/claude-code) sessions and gives
you one place to focus, launch, resume, and kill them. One color-coded
tile per project working directory, with per-project preferences and live
activity indicators. Optional fit-to-list window sizing, a persistent
scratchpad, and a Manage dialog with a 20-language locale picker that
switches the UI in place.

The use case: you run Claude Code across many projects. Without this
tool, each session lives in its own terminal window and switching means
hunting through your taskbar. With it, every running session shows up
as a tile — and dormant projects you've worked on before stay listed
so you can re-launch them with one click.

## Headline features

These are the things worth highlighting to a reviewer:

### Multi-session-aware context-% disambiguation

This is the technical heart of the project and the easiest signal
that the author actually used the tool for real work — not
just a weekend toy.

**The problem:** Claude Code stores per-pid metadata at
`~/.claude/sessions/<pid>.json`, but that file isn't always
authoritative. After a `/clear`, the session keeps writing to a
*new* JSONL transcript while the metadata file still references
the previous one. Run two `claude` sessions in the same project
folder and you have two pids whose per-pid metadata may be stale
in different ways — and a project directory with two real JSONLs.

**Why the naive approach fails:** "show the newest JSONL in the
project dir" is the obvious heuristic. It produces the same
context-% reading for both pids — both tiles show identical
percentages even when the underlying sessions are at completely
different states. Worse, when one session uses a tool and the
other doesn't, the activity dots also alias.

**How this project solves it:** project-coordinated JSONL
resolution lives in `session_manager.config.resolve_jsonls_for_pids`.
The algorithm is two passes:

1. **First pass** — try `~/.claude/sessions/<pid>.json` for each
   pid. If the metadata points to a JSONL that still exists,
   claim it for that pid.
2. **Second pass** — for pids whose metadata is stale (one or
   both), enumerate the remaining unclaimed JSONLs in the project
   dir, sort them newest-first, and assign them to unclaimed pids
   ordered by process create-time descending. Newer pid → newer
   JSONL.

The result: each pid gets a distinct, correct transcript file,
each tile shows its own context %, and the activity dots reflect
each session's actual state.

This is the kind of detail that's invisible to a reviewer reading
the README but matters every time you actually run two sessions
in one project folder.

### Live activity state, derived from the JSONL transcript

Each tile shows an activity dot:
- **Orange (working)** — Claude is processing
- **Green (done)** — Claude has explicitly ended its turn
- **Red blinking (awaiting Yes/No prompt)** — Claude is waiting on
  permission before a tool call

Detection is purely from the JSONL file's last `assistant`/`user`
record + idle time, with an mtime-keyed LRU cache (256 entries) so the
hot path is one `stat()` per session per refresh. No psutil-heavy CPU
sampling.

### Internationalization in 20 languages with live switching

Full `gettext` + Babel stack. Open the Manage dialog, pick a language,
and the UI re-translates in place — no app restart, no flicker. Tested
across 20 locales:

> English · Español · Français · Italiano · Deutsch · 日本語 · 한국어 ·
> 简体中文 · Português (Brasil) · Русский · العربية · اردو · فارسی ·
> Nederlands · Polski · Türkçe · Bahasa Indonesia · Tiếng Việt · ไทย ·
> हिन्दी

Notable details:
- **CLDR-correct plurals.** Russian's three forms (one/few/many),
  Arabic's six, Polish's three, CJK's single form.
- **Locale-aware formatting.** Dates, numbers, percentages flow through
  Babel — German `1.234.567`, Hindi lakhs (`12,34,567`), Japanese
  `2026/04/30`, Arabic RTL-direction marks in dates.
- **Live retranslation registry.** Translatable widgets register
  themselves on creation; `set_locale()` walks the registry and
  re-applies translated values in place.

i18n is intentionally framed as a reference-quality example of
localized UI in a desktop Python app — both the code and the
[TRANSLATIONS.md](TRANSLATIONS.md) contributor flow.

### Per-project persistence with auto-registration

Run `claude` in a folder once and it shows up in the manager forever as
a dormant tile, ready to relaunch. Per-project preferences (icon,
label, color, pin to top, hide, note) persist across runs in
`projects.json`. A removal log (`removed.jsonl`, capped at 500 records)
lets you recover entries you've dropped.

## Feature list

- **Live session list** — auto-refreshes every 2.5 s
- **Color-coded tiles** — auto-hashed per project, user-overridable
- **Activity dot** — working / done / awaiting-prompt
- **Context-window %** — four-tier color palette (green / amber / red / dark red)
- **Per-tile context menu** — focus, launch new, resume, open terminal
  in cwd, open folder in file manager, copy path, edit prefs, pin/hide,
  kill orphan
- **+ Add folder** — register a project that isn't currently running
- **Manage dialog** — browse every known project, change language,
  open the removed-entries log
- **Scratchpad** — persistent plain-text notebook, debounced auto-save,
  Copy-all-to-clipboard
- **Fit-to-list height** — optional vertical auto-resize capped at the
  monitor's work area
- **Two-row header** — title + actions split so long-translation
  locales (German, Polish) don't clip buttons
- **20 supported locales with live switching** — see above

## Architecture

Python 3.10+, Tkinter for UI, psutil for process detection,
gettext + Babel for i18n.

```
windows/
├── claude_session_manager.py        entry-point shim
├── pyproject.toml
├── scripts/
│   ├── i18n_build.py                builds .po/.mo from the
│   │                                shared master at ../../locales/source/
│   └── diagnose_processes.py        cross-platform-style detection
│                                    diagnosis (Windows-only at runtime)
├── tests/                           pytest suite (258 unit tests)
└── session_manager/                 ── Python package ──
    ├── config.py                    ProjectsConfig, JSONL tail-reader,
    │                                mtime LRU cache (256), removed log
    │                                cap (500), config-dir auto-migration,
    │                                resolve_jsonls_for_pids
    ├── detection.py                 _is_claude_process, scan_sessions,
    │                                Session dataclass
    ├── ui.py                        App + Tile + 5 dialogs
    ├── i18n.py                      gettext + Babel wrapper,
    │                                retranslation registry,
    │                                locale-change callbacks,
    │                                direction-aware layout helpers
    └── backends/
        ├── base.py                  Backend abstract interface
        └── windows.py               pywin32 (HWND, EnumWindows, wt.exe)

locales/                             ── shared across platforms ──
├── source/strings.py                single source-of-truth: SOURCE_STRINGS,
│                                    PLURALS, T (per-lang dict),
│                                    TP (plural forms)
└── build/windows/<lang>/LC_MESSAGES/
    ├── messages.po                  built from the master
    └── messages.mo                  (committed for fresh-clone runs)
```

**Process detection** uses three matchers, ordered cheapest-first:

1. Process name starts with `claude` (Windows kernel `comm`)
2. argv[0] basename matches `{claude, claude.exe, claude-code,
   claude-code.exe}` — covers wrapper-launched cases
3. node + Claude Code script path in argv (legacy installs)

**Window resolution** walks the parent chain via psutil to find the
hosting terminal (Windows Terminal, cmd.exe, PowerShell, etc.).

## Platform support

| Platform | Status |
|----------|--------|
| Windows  | First-class. Verified against live desktop sessions. |

Other platforms (Mac, Linux) are not supported by this Python app.

### Why Windows-only here

The original prototype was cross-platform (Linux/X11 via wmctrl,
macOS via psutil + AppleScript), but the Tkinter form factor turned
out to differ enough between desktop environments that delivering
a quality experience on each required platform-specific layout,
window-management, and idiom decisions that pulled the codebase in
incompatible directions.

**Mac:** a separate native Mac app (Swift / SwiftUI) is planned and
will live under [`mac/`](mac/) in this repo. It will share the
translation source-of-truth at [`locales/source/`](locales/source/)
via a sibling build script that emits Apple-format `.strings` /
`.xliff` from the same master used by this Windows app's
`.po` / `.mo`. Application code, layout, and backend logic are
not shared.

**Linux:** the pre-removal Linux/X11 (`wmctrl`) backend is
recoverable from git history (commit `4aafc68` and earlier) for
anyone who wants to base work on it. A Linux PR for this Python app
is not currently being solicited — without a maintainer with a live
Linux desktop development environment, claims of "working on Linux"
become aspirational rather than tested. If a contributor steps
forward willing to verify each release against a live X11 system and
respond to platform-specific bug reports, that's a conversation we'd
welcome.

## Tests

- **258 fast unit tests** (~2 s)
- **Pre-commit hook** runs the suite before every commit
  (`.githooks/pre-commit` — runs `pytest` from `windows/`)
- **CI matrix** on GitHub Actions: `windows-latest` × Python
  3.10 / 3.11 / 3.12 / 3.13 (4 cells). Triggers on push to any
  branch and on PRs targeting `main`.
- **What's covered:** ProjectsConfig (JSONL parsing, jsonl resolver,
  context %, removed log, config-dir migration), detection
  (`_is_claude_process` matchers, scan + dedup), pure-logic UI helpers
  (formatters, color-tier mappings), the i18n module (translation,
  plurals, locale-aware formatters, retranslation registry,
  direction-aware layout helpers).
- **What's deliberately uncovered:** the Tk dialog/Tile/App classes
  (Tk integration is flaky in headless CI) and the Windows backend
  (imports pywin32 unconditionally and needs a live desktop session
  to exercise meaningfully).

## Run it

```bash
git clone https://github.com/Irfan-Gowani/claude-session-manager.git
cd claude-session-manager/windows
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python claude_session_manager.py
```

Then run `claude` in some project folders and watch tiles appear.
Click a tile to focus its terminal; right-click for the per-tile menu.

## Honest weak spots

For the reviewer's awareness:

- **Tier-3 translations are machine-translated starting points.**
  Native-speaker refinement is welcome via PR — the contribution flow
  in [TRANSLATIONS.md](TRANSLATIONS.md) is intentionally low-friction.
- **Tk integration tests are deliberately absent.** Tk-headless CI is
  flaky enough that the team-of-one decision was to cover pure logic
  exhaustively and let UI integration ride on manual exercise +
  pre-commit pytest.

## Where to look in the repo

| File | Purpose |
|---|---|
| [README.md](README.md) | Top-level multi-app overview |
| [windows/README.md](windows/README.md) | Public install + features for the Windows app |
| [mac/README.md](mac/README.md) | Mac app placeholder + plan |
| [CHANGELOG.md](CHANGELOG.md) | Keep-a-Changelog format; `[Unreleased]` is current |
| [BACKLOG.md](BACKLOG.md) | Active queue, prioritized |
| [BUGS.md](BUGS.md) | Open + Won't fix |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Dev setup, PR guidelines |
| [TRANSLATIONS.md](TRANSLATIONS.md) | Translator contributor flow |
| [SECURITY.md](SECURITY.md) | Vuln-report policy |
| `locales/source/strings.py` | Shared single source of truth for translations |
| `windows/session_manager/i18n.py` | The i18n implementation worth reading |
| `windows/session_manager/config.py` | JSONL parsing + multi-session disambiguation |
| `windows/session_manager/ui.py` | Tk app + 5 dialogs (~2,000 lines) |
