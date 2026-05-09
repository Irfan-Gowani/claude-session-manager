# Contributing

Thanks for your interest. This is a small solo project but contributions
are welcome — especially translation refinements and bug reports.

This repo hosts the Windows Tk app under `windows/` and a placeholder
for a future native Mac app under `mac/`. The two apps share a
single source of truth for translations under `locales/source/`.

## Getting set up (Windows app)

```bash
git clone <repo-url> claude_session_manager
cd claude_session_manager/windows

python -m venv .venv
.venv\Scripts\activate

pip install -e ".[dev]"
```

Run the app:

```bash
python claude_session_manager.py
```

Run the tests (~2 seconds):

```bash
python -m pytest
```

## Pre-commit hook

A pre-commit hook runs the Windows app's test suite before every
commit. Activate it on a fresh clone:

```bash
git config core.hooksPath .githooks
```

Bypass via `git commit --no-verify` is discouraged. CI will catch what
the hook would have.

## Pull requests

- One logical change per PR. Multi-feature PRs are harder to review and
  partial-revert when something doesn't pan out.
- Tests for new behavior. UI/Tk tests are flaky; pure-logic helpers
  should be testable without a Tk root.
- Match the surrounding style. The codebase favors short, direct
  comments that explain *why*, not *what*.
- If your change touches user-facing strings in the Windows app, mark
  them with `_()` / `ngettext()` / `t()` from `session_manager.i18n`,
  add the source string to `locales/source/strings.py`, and follow the
  [translation flow](TRANSLATIONS.md).

## Translation contributions

See [TRANSLATIONS.md](TRANSLATIONS.md). The short version:

1. Edit `locales/source/strings.py` — the single source of truth.
   Add or refine entries in the per-language `T[lang]` dict (or
   `TP[lang]` for plural forms).
2. From `windows/`, run `python scripts/i18n_build.py` to regenerate
   the Windows-format `.po`/`.mo` catalogs at
   `locales/build/windows/<lang>/LC_MESSAGES/`.
3. Verify by launching the Windows app and switching to your language
   via the Manage dialog.
4. Submit a PR with the edits to `locales/source/strings.py` plus
   the regenerated `locales/build/windows/<lang>/LC_MESSAGES/*.po`
   and `messages.mo` files.

## Issue reports

- Bug reports should include: what you did, what you expected, what
  happened, your Windows version, and the Python version.
- A reproducible repro case is gold. If you can describe steps that
  consistently trigger the bug, that's most of the work.
- Logs from a terminal launch (`python -X utf8 claude_session_manager.py`) are
  helpful when the issue produces a Python traceback.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).
Be excellent to each other.

## Security

For security issues, see [SECURITY.md](SECURITY.md) — please don't
file them in the public issue tracker.
