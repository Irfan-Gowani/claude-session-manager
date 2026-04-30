# Contributing

Thanks for your interest. This is a small solo project but contributions
are welcome — especially translation refinements, Linux verification,
and bug reports.

## Getting set up

```bash
git clone <repo-url> claude_session_manager
cd claude_session_manager

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux:
source .venv/bin/activate

pip install -e ".[dev]"
```

Run the app:

```bash
python claude_session_manager.py
```

Run the tests (~3 seconds):

```bash
python -m pytest
```

## Pre-commit hook

A pre-commit hook runs the test suite before every commit. Activate it
on a fresh clone:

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
- If your change touches user-facing strings, mark them with `_()` /
  `ngettext()` / `t()` from `switcher.i18n` and follow the
  [translation flow](TRANSLATIONS.md).

## Translation contributions

See [TRANSLATIONS.md](TRANSLATIONS.md). The short version:

1. Edit `switcher/locales/<lang>/LC_MESSAGES/messages.po` directly, or
   add/refine entries in `scripts/i18n_build.py`'s `T[lang]` dict.
2. Run `python scripts/i18n_build.py` to recompile the `.mo` catalogs.
3. Verify by launching the app and switching to your language via the
   Manage dialog.
4. Submit a PR with both the `.po` and `.mo` files.

## Issue reports

- Bug reports should include: what you did, what you expected, what
  happened, your platform (Windows version / Linux distro), and the
  Python version.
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
