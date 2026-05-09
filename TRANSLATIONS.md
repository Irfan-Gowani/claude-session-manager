# Translating Claude Session Manager

The Windows app ships with a localized UI in 20 languages. **Refinements
and new locales are very welcome** — translation contributions are some
of the most useful PRs you can submit. This document walks you through
the contributor flow.

## How translations work in this project

- **Source language:** English. All strings are written in English in
  the source code, marked with `_()` / `ngettext()` / `t()` /
  `tn()` / `configure_tr()` / `title_tr()` from `session_manager.i18n`.
- **Single source of truth:** [`locales/source/strings.py`](locales/source/strings.py)
  holds the master `SOURCE_STRINGS` list, plural pairs (`PLURALS`),
  and per-language translation tables (`T[lang]`, `TP[lang]`). The
  Windows app and any future platform-native app (e.g. the planned
  Mac app under `mac/`) all read from the same master.
- **Build to platform-native formats.** The Windows build script
  ([`windows/scripts/i18n_build.py`](windows/scripts/i18n_build.py))
  imports the master and emits Python `.po`/`.mo` catalogs into
  `locales/build/windows/<lang>/LC_MESSAGES/`. When the Mac app
  starts, a sibling Mac build script will emit Apple-format
  `.strings`/`.xliff` from the same master into `locales/build/mac/`.
- **Runtime translation.** The Windows app uses Python's stdlib
  `gettext` to read `.mo` at runtime, with Babel for plural rules and
  locale-aware date / number / percent formatting.

## Coverage

All 20 supported locales — en (source), es, fr, it, de, ja, ko, zh_CN,
pt_BR, ru, ar, ur, fa, nl, pl, tr, id, vi, th, hi — carry the full
~89-string surface. Translation quality is a machine-translated initial
pass authored by Claude — fluent for the major languages, passable
elsewhere. Native-speaker refinement is the goal of contributor PRs.

All contributor PRs are reviewed before merge; the maintainer retains
discretion over what lands.

## Submitting a translation refinement (existing language)

Pick whichever workflow you prefer:

### Option A — edit the master file (recommended for small batches)

Open [`locales/source/strings.py`](locales/source/strings.py) and find
the `T["<your-lang>"]` dict. Add or refine entries as
`"English source": "Your translation"`. Then rebuild from the Windows
app directory:

```bash
cd windows
python scripts/i18n_build.py
```

The script regenerates
`locales/build/windows/<lang>/LC_MESSAGES/messages.po` and `messages.mo`.
Verify by running the app, opening Manage, and selecting your language —
the new translations should appear in place.

### Option B — edit the .po file directly

If you have a tool for editing `.po` files (Poedit, Lokalize, vim
with po.vim, etc.), edit
`locales/build/windows/<lang>/LC_MESSAGES/messages.po` directly. **Then
copy your edits back into `locales/source/strings.py` `T["<lang>"]`
dict** — the master is the source of truth, and a future build pass
will overwrite the `.po` from the master if you skip this step. Run
the build script to regenerate the `.mo`:

```bash
cd windows
python scripts/i18n_build.py
```

## Adding a new language

1. Add the new locale code + native name to `SUPPORTED_LOCALES` in
   [`windows/session_manager/i18n.py`](windows/session_manager/i18n.py).
2. Add a `T["<code>"]` dict in [`locales/source/strings.py`](locales/source/strings.py)
   with translations for every entry in `SOURCE_STRINGS`.
3. If the language has plural rules different from English (singular /
   plural by `n == 1`), add a `TP["<code>"]` entry in the same file
   with the right number of forms per the language's
   [CLDR plural rules](https://www.unicode.org/cldr/charts/latest/supplemental/language_plural_rules.html).
4. Run `python windows/scripts/i18n_build.py` to compile.
5. Verify in the Windows app: launch, open Manage, select the new
   language.

## Plural forms reference

Common patterns by family — full reference in CLDR:

| Languages | Forms | Example |
|-----------|-------|---------|
| en, es, fr, it, de, pt_BR, nl, id, tr, hi, ur, fa | 2 | `n == 1` vs `other` |
| ja, ko, zh_CN, vi, th | 1 | All counts use the same form |
| ru, pl | 3 | one / few / many |
| ar | 6 | zero / one / two / few / many / other |

The master file's `TP` dict already contains the right tuple length per
language for the project's existing `("{n} session", "{n} sessions")`
plural pair. When you add new plural pairs, follow the same shape.

## What gets translated, what doesn't

**Translated** — anything authored in this codebase as English text:

- Dialog titles, button labels, menu items, status text, error
  messageboxes, hints.
- Format-string templates: `_("{n} session(s)").format(n=count)` —
  the *template* is translated; the value `{n}` is interpolated
  at runtime.
- Plurals: `ngettext("session", "sessions", n)`.

**Not translated** — pass-through:

- Project paths (`E:\Projects\python\my_project`).
- User-entered preferences from `projects.json`: project labels,
  custom icons, notes — the user's own content.
- Window titles from terminals (set by the OS / shell).
- PIDs, percentages (digits), color hex values, process names.

## Style guide

- Match the source string's tone. The app's voice is concise, direct,
  slightly informal.
- Preserve `{placeholders}` exactly — do not translate the names inside
  braces.
- Keep button labels short. UI containers have fixed widths;
  longer-than-English translations may clip. Test in the app.
- Punctuation and spacing should follow your locale's conventions
  (e.g. French puts non-breaking space before `:` and `?`).
- `…` (ellipsis) at the end of menu items / button labels means "this
  opens a dialog" — preserve this convention.
- For RTL languages (ar, ur, fa), the text itself should be in RTL
  order; the layout direction (scrollbar side, button order, etc.) is
  handled separately by the i18n layer.

## Testing your changes

```bash
cd windows

# Compile catalogs after editing
python scripts/i18n_build.py

# Run the i18n unit-test suite
python -m pytest tests/test_i18n.py -v

# Launch the app in your locale to eyeball it
python -X utf8 claude_session_manager.py
# Then: Manage… → Language → pick your language
```

The pre-commit hook runs the full test suite before every commit so
syntax errors / missing keys are caught early.

## Submitting your PR

- One language per PR keeps reviews simple.
- Include both the master file edits (`locales/source/strings.py`) and
  the regenerated `.po` and `.mo` files
  (`locales/build/windows/<lang>/LC_MESSAGES/`) in the commit.
- Note in the PR description whether you're a native speaker, fluent,
  or improving machine-translated output — this helps reviewers weigh
  the changes.
- If you're adjusting plural forms or fixing a CLDR rule, mention the
  rule explicitly so reviewers can verify against CLDR data.

Thank you for contributing.
