# Claude Session Manager

> One place to focus, launch, resume, and orchestrate every running
> [Claude Code](https://www.anthropic.com/claude-code) session across
> all your projects — with a 20-language UI that switches in place.

![Claude Session Manager — seven project tiles showing live activity states and context-window percentages](windows/assets/hero.png)

*Screenshots: Windows app (`windows/`). The Mac app under `mac/` is
planned but not yet started.*

This repository hosts platform-specific implementations of Claude
Session Manager. The desktop form factor differs enough between
operating systems that each gets a native implementation rather
than a shared cross-platform port — but they all share the same
single source of truth for translations.

## Apps in this repo

| Directory | Status | Stack |
|---|---|---|
| [`windows/`](windows/) | v1.0.0 — first release | Python + Tkinter |
| [`mac/`](mac/) | Planned, not started | Native (Swift/SwiftUI) |

If you're on Windows, see [`windows/README.md`](windows/README.md)
for install and usage. If you're on Mac, the native app is on the
roadmap — track [`mac/README.md`](mac/README.md) for status.

## What's shared across platforms

- **Translations** — single source of truth at
  [`locales/source/strings.py`](locales/source/strings.py). Each
  platform's build script consumes the same master and emits its
  native runtime format (`.po`/`.mo` for Python, `.strings`/`.xliff`
  for Apple). Translators contribute once; both apps benefit.
- **Project documentation, license, governance, contribution
  flow** — top-level files (`LICENSE`, `CHANGELOG.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `TRANSLATIONS.md`).
- **Issue tracker** — one repo, one set of GitHub Issues. Use the
  `windows` / `mac` labels to scope by app.

## What is not shared

- Application code — the platform stacks are independent codebases.
- Backend logic for window detection, terminal spawning, process
  inspection — implementation differs per platform.
- UI layout — each platform follows its own native idioms.

---

# Engineering deep-dive (Windows app)

The rest of this document is a technical deep-dive on the Windows
implementation — useful if you're evaluating the project's depth
or contributing to the Windows codebase. End-user install + usage
lives in [`windows/README.md`](windows/README.md).

## What it is

A Tkinter desktop application that watches your running Claude
Code sessions and gives you one place to focus, launch, resume,
and kill them. One color-coded tile per project working directory,
with per-project preferences and live activity indicators. Optional
fit-to-list window sizing, a persistent scratchpad, and a Manage
dialog with a 20-language locale picker that switches the UI in
place.

The use case: you run Claude Code across many projects. Without
this tool, each session lives in its own terminal window and
switching means hunting through your taskbar. With it, every
running session shows up as a tile — and dormant projects you've
worked on before stay listed so you can re-launch them with one
click.

## Headline features

These are the things worth highlighting to someone evaluating
the engineering depth:

### Multi-session-aware context-% disambiguation

This is the technical heart of the project and the easiest signal
that the author actually used the tool for real work — not just
a weekend toy.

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
record + idle time, with an mtime-keyed LRU cache (256 entries) so
the hot path is one `stat()` per session per refresh. No psutil-
heavy CPU sampling.

### Internationalization in 20 languages with live switching

Full `gettext` + Babel stack. Open the Manage dialog, pick a
language, and the UI re-translates in place — no app restart, no
flicker. Tested across 20 locales:

> English · Español · Français · Italiano · Deutsch · 日本語 · 한국어 ·
> 简体中文 · Português (Brasil) · Русский · العربية · اردو · فارسی ·
> Nederlands · Polski · Türkçe · Bahasa Indonesia · Tiếng Việt · ไทย ·
> हिन्दी

Notable details:
- **CLDR-correct plurals.** Russian's three forms (one/few/many),
  Arabic's six, Polish's three, CJK's single form.
- **Locale-aware formatting.** Dates, numbers, percentages flow
  through Babel — German `1.234.567`, Hindi lakhs (`12,34,567`),
  Japanese `2026/04/30`, Arabic RTL-direction marks in dates.
- **Live retranslation registry.** Translatable widgets register
  themselves on creation; `set_locale()` walks the registry and
  re-applies translated values in place.
- **Direction-aware layout.** A `repack_on_direction_flip()`
  helper plus `logical_side()` / `logical_anchor()` /
  `logical_justify()` route every directional pack/anchor/justify
  callsite through the active locale's text direction. Containers
  flip their children's pack sides automatically when the user
  switches between an LTR and an RTL locale (Arabic, Urdu, Farsi).

i18n is intentionally framed as a reference-quality example of
localized UI in a desktop Python app — both the code and the
[TRANSLATIONS.md](TRANSLATIONS.md) contributor flow.

### Per-project persistence with auto-registration

Run `claude` in a folder once and it shows up in the manager
forever as a dormant tile, ready to relaunch. Per-project
preferences (icon, label, color, pin to top, hide, note) persist
across runs in `projects.json`. A removal log (`removed.jsonl`,
capped at 500 records) lets you recover entries you've dropped.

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

**Window resolution** walks the parent chain via psutil to find
the hosting terminal (Windows Terminal, cmd.exe, PowerShell, etc.).

## Tests

- **258 fast unit tests** (~2 s)
- **Pre-commit hook** runs the suite before every commit
  (`.githooks/pre-commit` — runs `pytest` from `windows/`)
- **CI matrix** on GitHub Actions: `windows-latest` × Python
  3.10 / 3.11 / 3.12 / 3.13 (4 cells). Triggers on push to any
  branch and on PRs targeting `main`.
- **What's covered:** ProjectsConfig (JSONL parsing, jsonl
  resolver, context %, removed log, config-dir migration),
  detection (`_is_claude_process` matchers, scan + dedup),
  pure-logic UI helpers (formatters, color-tier mappings), the
  i18n module (translation, plurals, locale-aware formatters,
  retranslation registry, direction-aware layout helpers).
- **What's deliberately uncovered:** the Tk dialog/Tile/App
  classes (Tk integration is flaky in headless CI) and the
  Windows backend (imports pywin32 unconditionally and needs a
  live desktop session to exercise meaningfully).

## Honest weak spots

- **All translations are a machine-translated initial pass.**
  Native-speaker refinement is welcome via PR — the contribution
  flow in [TRANSLATIONS.md](TRANSLATIONS.md) is intentionally
  low-friction.
- **Tk integration tests are deliberately absent.** Tk-headless
  CI is flaky enough that the team-of-one decision was to cover
  pure logic exhaustively and let UI integration ride on manual
  exercise + pre-commit pytest.

## Where to look in the repo

| File | Purpose |
|---|---|
| [windows/README.md](windows/README.md) | Public install + features for the Windows app |
| [mac/README.md](mac/README.md) | Mac app placeholder + plan |
| [CHANGELOG.md](CHANGELOG.md) | Keep-a-Changelog format; release history |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Dev setup, PR guidelines |
| [TRANSLATIONS.md](TRANSLATIONS.md) | Translator contributor flow |
| [SECURITY.md](SECURITY.md) | Vuln-report policy |
| `locales/source/strings.py` | Shared single source of truth for translations |
| `windows/session_manager/i18n.py` | The i18n implementation worth reading |
| `windows/session_manager/config.py` | JSONL parsing + multi-session disambiguation |
| `windows/session_manager/ui.py` | Tk app + 5 dialogs (~2,000 lines) |

## Contributors

- **[Irfan Gowani](https://github.com/Irfan-Gowani)** — design, architecture, code, translation review, maintenance.
- **[Claude Code](https://www.anthropic.com/claude-code)** (Anthropic) — pair-programming partner: implementation across the i18n / RTL / dialog layers, test scaffolding, doc drafting. Commit-level co-authorship recorded in `Co-Authored-By:` trailers throughout the history.

## License

Apache License 2.0. See [LICENSE](LICENSE).

---

Claude Session Manager is an independent community tool for Claude
Code users. "Claude" and "Claude Code" are trademarks of Anthropic,
PBC. Their use in the project name and documentation is descriptive
(nominative) — naming what the tool works with — and does not imply
affiliation with, sponsorship by, or endorsement from Anthropic.
