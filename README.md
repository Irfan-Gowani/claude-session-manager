# Claude Session Manager

A small Tkinter desktop app that watches your running [Claude Code](https://www.anthropic.com/claude-code)
sessions and gives you one place to focus, launch, resume, and kill them.
One color-coded tile per project working directory, with per-project
preferences (icon, label, color, pin, hide, note) and live activity
indicators (working / done / awaiting Yes-No prompt). Optional fit-to-list
window sizing, a persistent scratchpad, and a Manage dialog with a 20-language
locale picker that switches the UI in place.

By Irfan Gowani.

## Status

Windows is the verified target. A Linux backend (X11 via `wmctrl`) is included
but **hasn't been exercised against a live system yet** — bug reports welcome
once you try it.

## Features

- **Live session list.** Auto-refreshes every 2.5 s. Each tile shows the
  project name, pid, an activity-state dot (orange = working, green = done,
  red blink = waiting on a Yes/No prompt), and an approximate context-window
  percentage with a four-tier color palette. When two sessions share a
  project folder, each tile reports its own context % — even when one
  session's per-pid metadata file has gone stale after a `/clear`.
- **Localized UI in 20 languages**, with **live in-app switching** — see
  the dedicated [Internationalization](#internationalization) section
  below.
- **Fit height.** Optional checkbox that resizes the window vertically so
  every tile is visible without scrolling, capped at the monitor's work
  area.
- **Per-project preferences.** Icon, label, color, pin to top, hide, note —
  saved per cwd and persisted across runs.
- **+ Add folder.** Register a project that isn't currently running, with an
  optional auto-launch prompt.
- **Manage / Removed.** Browse every project the app has ever seen; remove
  entries (logged to `removed.jsonl` so removals are recoverable).
- **Per-tile actions** (right-click): focus the terminal, launch another
  session, resume a previous session, open a plain terminal in the cwd, open
  the folder in your file manager, copy the path, edit prefs, pin/hide.
- **Scratchpad.** A persistent plain-text notebook, auto-saved on every
  edit. Type freely; "Copy all" sends the contents to your clipboard.
- **Kill orphan.** When a Claude process is still running but its terminal is
  gone, you can terminate it from the tile's context menu.

## Internationalization

i18n is a first-class concern in this project, intended as a
reference-quality reference example of localized UI in a
desktop Python app.

**Twenty supported languages**, displayed in their native script in
the language picker:

| Direction | Languages |
|-----------|-----------|
| Left-to-right | English · Español · Français · Italiano · Deutsch · 日本語 · 한국어 · 简体中文 · Português (Brasil) · Русский · Nederlands · Polski · Türkçe · Bahasa Indonesia · Tiếng Việt · ไทย · हिन्दी |
| Right-to-left | العربية · اردو · فارسی |

**Live switching.** Open the Manage dialog, pick a language, and the
UI re-translates in place — no app restart required. Default locale
on first launch is detected from the OS; the picker also has a
"System default" entry that clears the override.

**Under the hood:**

- **Translation:** Python's stdlib `gettext` paired with
  [Babel](https://babel.pocoo.org/). Catalogs live at
  `switcher/locales/<code>/LC_MESSAGES/messages.{po,mo}`.
- **Plurals:** [CLDR](https://cldr.unicode.org/)-correct via
  `ngettext`. Each locale uses its own rule set — Russian's three
  forms (one / few / many), Arabic's six, Polish's three, CJK /
  Vietnamese / Thai's single form.
- **Locale-aware formatting.** Dates, numbers, and percentages flow
  through Babel and respect each locale's conventions: German
  period-thousands separator (`1.234.567`), Hindi lakhs grouping
  (`12,34,567`), Japanese full-width slash dates (`2026/04/30`),
  Arabic RTL-direction marks in dates, etc.
- **Live retranslation.** Translatable widgets register themselves
  with a module-level i18n registry on creation. `set_locale()`
  walks the registry and re-applies each entry's translated value in
  place — no widget destroy/rebuild, no app restart, no flicker.

**Translation quality** varies by language. Tier 1 (en, es, fr, it,
de, ja, ko, zh_CN, pt_BR, ru, ar) carry the full ~95-string surface;
Tier 3 (ur, fa, nl, pl, tr, id, vi, th, hi) carry the ~40
most-visible strings and fall through to the English source for the
remainder. The Tier-3 pass is a machine-translated starting point —
native-speaker refinements via PR are very welcome. See
[TRANSLATIONS.md](TRANSLATIONS.md) for the contributor flow.

## Requirements

- Python 3.10 or newer
- `psutil` (all platforms)
- `pywin32` (Windows only — `win32api`, `win32gui`, `win32process`, `win32con`)
- `babel` (locale-aware date/number formatting and translation catalogs)

## Install

```bash
git clone <repo-url> claude_session_manager
cd claude_session_manager

# (Recommended) virtualenv
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux:
source .venv/bin/activate

# Dependencies
pip install psutil babel     # all platforms
pip install pywin32          # Windows only

# Run
python claude_session_manager.py
```

Platform notes:

- **Linux:** Wayland focus is currently unsupported; X11 only. Install
  `wmctrl` (`apt install wmctrl` / `dnf install wmctrl`) — without it, focus
  becomes a no-op and the rest of the app degrades gracefully.

## Configuration

State lives under a per-user directory:

| Platform | Path |
|----------|------|
| Windows  | `%APPDATA%\claude_session_manager\` |
| Linux    | `$XDG_CONFIG_HOME/claude_session_manager/` (default `~/.config/claude_session_manager/`) |

If you previously ran a pre-release build that stored data under
`claude_switcher/`, the app renames that directory to
`claude_session_manager/` on first launch so existing preferences,
removal log, and scratchpad contents carry over automatically. No
action required on your end.

Files:

- `projects.json` — per-project preferences (atomic writes; safe across
  crashes).
- `removed.jsonl` — append-only log of projects you've removed via
  Manage… → Remove. Browsable via Manage… → Removed entries.
- `scratchpad.md` — scratchpad contents.

There's nothing to edit by hand; the dialogs cover everything.

## Keyboard

The UI is mouse-first. The keyboard bindings that exist:

- `Esc` — close any open dialog.
- `Return` — save the Edit dialog.

Broader keyboard accessibility (Tab-focusable tiles, `Return` to focus a
terminal, a key for the context menu) is on the roadmap.

## Tests

```bash
pip install pytest
python -m pytest
```

The suite is 235 fast unit tests (~3 s). UI dialog/Tile/App classes and
the Windows backend remain intentionally uncovered — Tk integration is
flaky and the Windows backend needs a live desktop session to exercise
meaningfully. Pure-logic UI helpers (formatters, color-tier mappings) and
the i18n module (translation, plurals, locale-aware formatters, the
widget retranslation registry) are covered.

A pre-commit hook runs the suite before every commit. To enable it on a
fresh clone:

```bash
git config core.hooksPath .githooks
```

(`git commit --no-verify` bypasses it; please don't.)

## Roadmap

See [BACKLOG.md](BACKLOG.md) for the live planned-work list and
[BUGS.md](BUGS.md) for known un-fixed issues. Roadmap highlights:

- Linux verification on a real X11 system.
- Per-user terminal-host override (iTerm2, Alacritty, PowerShell, …).
- Dock-as-sidebar mode (Float / Dock left / Dock right) with auto-snap of
  the focused terminal into the remaining half.
- More UI test coverage as the layer matures.
- Networked sessions over SSH (parked, full design notes in BACKLOG.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).
