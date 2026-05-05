# Translating Claude Session Manager

The app ships with a localized UI in 20 languages. **Refinements and
new locales are very welcome** — translation contributions are some
of the most useful PRs you can submit. This document walks you
through the contributor flow.

## How translations work in this project

- **Source language:** English. All strings are written in English in
  the source code, marked with `_()` / `ngettext()` / `t()` /
  `tn()` / `configure_tr()` / `title_tr()` from `session_manager.i18n`.
- **Translation backend:** Python stdlib `gettext` + Babel. Catalogs
  live at `session_manager/locales/<code>/LC_MESSAGES/messages.{po,mo}`.
- **Single source of truth:** `scripts/i18n_build.py` holds the master
  list of source strings (`SOURCE_STRINGS`) and per-language
  translation tables (`T[lang]`). Running the script regenerates both
  the human-readable `.po` files and the compiled `.mo` catalogs from
  those tables.

## Coverage

| Tier | Languages | Coverage |
|------|-----------|----------|
| 1    | en (source), es, fr, it, de, ja, ko, zh_CN, pt_BR, ru, ar | ~95 strings (full UI surface) |
| 3    | ur, fa, nl, pl, tr, id, vi, th, hi | ~40 most-visible strings |

Tier-3 entries beyond the ~40 fall through to the English source at
runtime. That keeps the app functional in every supported locale
even where translations are incomplete, and gives volunteer
contributors clear "next strings to translate" targets.

## Submitting a translation refinement (existing language)

Pick whichever workflow you prefer:

### Option A — edit the build script (recommended for small batches)

Open `scripts/i18n_build.py` and find the `T[<your-lang>]` dict. Add
or refine entries as `"English source": "Your translation"`. Then:

```bash
python scripts/i18n_build.py
```

The script regenerates `session_manager/locales/<lang>/LC_MESSAGES/messages.po`
and `messages.mo`. Verify by running the app, opening Manage, and
selecting your language — the new translations should appear in
place.

### Option B — edit the .po file directly

If you have a tool for editing `.po` files (Poedit, Lokalize, vim
with po.vim, etc.), edit
`session_manager/locales/<lang>/LC_MESSAGES/messages.po` directly. After
editing, regenerate the `.mo` from your `.po`:

```bash
python -c "from babel.messages.pofile import read_po; from babel.messages.mofile import write_mo; cat = read_po(open('session_manager/locales/<lang>/LC_MESSAGES/messages.po','rb')); write_mo(open('session_manager/locales/<lang>/LC_MESSAGES/messages.mo','wb'), cat)"
```

(Or run `python scripts/i18n_build.py` to regenerate everything from
the build script — but only if you've also synced the changes back
into the script's `T[lang]` dict, or your direct `.po` edit will be
overwritten.)

## Adding a new language

1. Open `scripts/i18n_build.py`.
2. Add the new locale code + native name to `SUPPORTED_LOCALES` in
   `session_manager/i18n.py`.
3. Add a `T["<code>"]` dict in `i18n_build.py` with at least the
   most-visible strings translated (~40 from the existing Tier-3
   languages is a good starting point).
4. If the language has plural rules different from English (singular
   / plural by `n == 1`), add a `TP["<code>"]` entry in the same
   script with the right number of forms per the language's
   [CLDR plural rules](https://www.unicode.org/cldr/charts/latest/supplemental/language_plural_rules.html).
5. Run `python scripts/i18n_build.py` to compile.
6. Verify in the app: launch, open Manage, select the new language.

## Plural forms reference

Common patterns by family — full reference in CLDR:

| Languages | Forms | Example |
|-----------|-------|---------|
| en, es, fr, it, de, pt_BR, nl, id, tr, hi, ur, fa, vi (last 2 are 1-form actually) | 2 | `n == 1` vs `other` |
| ja, ko, zh_CN, vi, th | 1 | All counts use the same form |
| ru, pl | 3 | one / few / many |
| ar | 6 | zero / one / two / few / many / other |

The build script's `TP` dict already contains the right tuple length
per language for the project's existing `("{n} session", "{n} sessions")`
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

- Project paths (`E:\Projects\python\cta_claude`).
- User-entered preferences from `projects.json`: project labels,
  custom icons, notes — the user's own content.
- Window titles from terminals (set by the OS / shell).
- PIDs, percentages (digits), color hex values, process names.

## Style guide

- Match the source string's tone. The app's voice is concise,
  direct, slightly informal.
- Preserve `{placeholders}` exactly — do not translate the names
  inside braces.
- Keep button labels short. UI containers have fixed widths;
  longer-than-English translations may clip. Test in the app.
- Punctuation and spacing should follow your locale's conventions
  (e.g. French puts non-breaking space before `:` and `?`).
- `…` (ellipsis) at the end of menu items / button labels means
  "this opens a dialog" — preserve this convention.
- For RTL languages, the text itself should be in RTL order; the
  layout direction is handled separately by the i18n layer.

## Testing your changes

```bash
# Compile catalogs after editing
python scripts/i18n_build.py

# Run the unit-test suite (translates / formats / registry)
python -m pytest tests/test_i18n.py -v

# Launch the app in your locale to eyeball it
python -X utf8 claude_session_manager.py
# Then: Manage… → Language → pick your language
```

The pre-commit hook also runs the full suite before every commit
so syntax errors / missing keys / etc. are caught early.

## Submitting your PR

- One language per PR keeps reviews simple.
- Include both the regenerated `.po` and `.mo` files in the commit.
- Note in the PR description whether you're a native speaker, fluent,
  or improving machine-translated output — this helps reviewers
  weigh the changes.
- If you're adjusting plural forms or fixing a CLDR rule, mention the
  rule explicitly so reviewers can verify against CLDR data.

Thank you for contributing.
