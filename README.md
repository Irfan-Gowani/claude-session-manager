# Claude Session Manager

> One place to focus, launch, resume, and orchestrate every running
> [Claude Code](https://www.anthropic.com/claude-code) session across
> all your projects — with a 20-language UI that switches in place.

![Claude Session Manager — seven project tiles showing live activity states and context-window percentages](assets/hero.png)

By Irfan Gowani · Apache License 2.0 · Windows + macOS, both verified
against live systems.

---

## Why this exists

If you use Claude Code seriously, you end up with several sessions
running at once — one in each project you're touching, sometimes more
than one in a single project. Without this tool, each session lives in
its own terminal window, and switching between them means hunting
through your taskbar. Re-launching the project you worked on yesterday
means remembering its path. Knowing how close any given session is to
running out of context means inspecting each one by hand.

Claude Session Manager surfaces all of that on one screen: every
running session as a color-coded tile, every project you've ever
worked in (running or not) as a re-launchable entry, and the
context-window percentage of each live session at a glance. Multi-
session aware, so two sessions in the same project don't alias to the
same percentage reading. Twenty-locale UI with live in-place language
switching, because i18n is a first-class feature of this project, not
an afterthought.

The mental model behind the design is sketched in
[*Vibe coding Claude Code: process for shipping real software*](https://www.linkedin.com/pulse/vibe-coding-claude-code-process-shipping-real-software-irfan-gowani-7zndf/)
— particularly the 60/75% context-budget heuristic that drives the
color-coded thresholds described below.

## Install

```bash
git clone https://github.com/Irfan-Gowani/claude-session-manager.git
cd claude-session-manager

# (Recommended) virtualenv
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS:
source .venv/bin/activate

# Editable install with dev extras (pulls deps from pyproject.toml)
pip install -e ".[dev]"

# Run
python claude_session_manager.py
```

Requires Python 3.10+. Dependencies pulled automatically: `psutil`,
`babel`, plus `pywin32` on Windows.

## Headline features

- **Live session list, multi-session aware.** Each tile shows the
  project name, pid, an activity-state dot (orange = working, green
  = done, red blink = awaiting Yes/No prompt). When two sessions
  share a project folder, each tile reports its own state — no
  aliasing.
- **Context budget at a glance.** Surfaces the 60% / 75% context
  budget across every running session. Color-coded thresholds
  (green / amber / red / dark red) tell you which sessions are safe
  for new work, which should wrap up small tasks, and which to end
  before they hit the limit.
- **Localized UI in 20 languages with live switching.** Open Manage
  → Language and the entire UI re-translates in place — no app
  restart, no flicker. Includes RTL locales (Arabic, Urdu, Farsi)
  with direction-aware layout.
- **Persistent project memory.** Run Claude in a folder once; it
  shows up as a dormant tile forever, ready to re-launch. Per-
  project icon, label, color, pin, hide, and note all persist
  across runs.
- **Per-tile actions** (right-click): focus the terminal, launch
  another session, resume a previous session, open a plain terminal
  in the cwd, open the folder in your file manager, copy the path,
  edit prefs, kill orphan.

For the full feature list, architecture sketch, and reviewer-oriented
weak-spot accounting, see [OVERVIEW.md](OVERVIEW.md).

## Internationalization

i18n is a first-class concern in this project, intended as a
reference-quality example of localized UI in a desktop Python app.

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
  `session_manager/locales/<code>/LC_MESSAGES/messages.{po,mo}`.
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

## Configuration

State lives under a per-user directory:

| Platform | Path |
|----------|------|
| Windows  | `%APPDATA%\claude_session_manager\` |
| macOS    | `~/Library/Application Support/claude_session_manager/` |

If you previously ran a pre-release build that stored data under
`claude_switcher/`, the app renames that directory to
`claude_session_manager/` on first launch so existing preferences,
removal log, and scratchpad contents carry over automatically. No
action required on your end.

Files:

- `projects.json` — per-project preferences (atomic writes; safe
  across crashes).
- `removed.jsonl` — append-only log of projects you've removed via
  Manage… → Remove. Browsable via Manage… → Removed entries.
- `scratchpad.md` — scratchpad contents.

There's nothing to edit by hand; the dialogs cover everything.

## Keyboard

The UI is mouse-first. The keyboard bindings that exist:

- `Esc` — close any open dialog.
- `Return` — save the Edit dialog.

Broader keyboard accessibility (Tab-focusable tiles, `Return` to focus
a terminal, a key for the context menu) is on the roadmap.

## Tests

```bash
pip install pytest
python -m pytest
```

The suite is 273 fast unit tests (~3 s). UI dialog/Tile/App classes
and the Windows backend remain intentionally uncovered — Tk integration
is flaky and the Windows backend needs a live desktop session to
exercise meaningfully. Pure-logic UI helpers (formatters, color-tier
mappings) and the i18n module (translation, plurals, locale-aware
formatters, the widget retranslation registry) are covered.

A pre-commit hook runs the suite before every commit. To enable it on
a fresh clone:

```bash
git config core.hooksPath .githooks
```

(`git commit --no-verify` bypasses it; please don't.)

## Roadmap

See [BACKLOG.md](BACKLOG.md) for the live planned-work list and
[BUGS.md](BUGS.md) for known issues. Roadmap highlights:

- Per-user terminal-host override (iTerm2, Alacritty, PowerShell, …).
- Dock-as-sidebar mode (Float / Dock left / Dock right) with auto-snap
  of the focused terminal into the remaining half.
- More UI test coverage as the layer matures.
- Networked sessions over SSH (parked; design notes in BACKLOG.md).

## Contributing

Bug reports, feature ideas, and translation refinements all welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md) for dev setup and PR
guidelines, [TRANSLATIONS.md](TRANSLATIONS.md) for the translator
contributor flow, [SECURITY.md](SECURITY.md) for vulnerability
reports, and the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).

---

Claude Session Manager is an independent community tool for Claude
Code users. "Claude" and "Claude Code" are trademarks of Anthropic,
PBC. Their use in the project name and documentation is descriptive
(nominative) — naming what the tool works with — and does not imply
affiliation with, sponsorship by, or endorsement from Anthropic.
