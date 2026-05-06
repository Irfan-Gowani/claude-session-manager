## Summary

<!-- 1-3 sentences. What does this PR do, and why? -->

## Type of change

- [ ] Bug fix (non-breaking)
- [ ] New feature (non-breaking)
- [ ] Translation refinement / new locale
- [ ] Documentation only
- [ ] Refactor / cleanup (no behavior change)
- [ ] Breaking change (please call this out explicitly below)

## Test plan

- [ ] `python -m pytest` (run from `windows/`) passes locally
- [ ] New behavior has corresponding tests (or rationale for why not)
- [ ] Manual verification on Windows

## Screenshots

<!-- For any UI change, please include before/after screenshots.
Drag-and-drop into this field. -->

## i18n notes

<!-- If this PR adds, removes, or changes user-facing strings:
- [ ] Strings are wrapped with `_()` / `ngettext()` / `t()` / `tn()`
      from `session_manager.i18n`
- [ ] Master at `locales/source/strings.py` updated
      (SOURCE_STRINGS / PLURALS / per-language T / TP dicts)
- [ ] `python windows/scripts/i18n_build.py` re-run; updated
      `locales/build/windows/<lang>/LC_MESSAGES/*.po` and `*.mo`
      files committed
- [ ] Tier-1 locales translated; Tier-3 locales fall through OK -->

## Breaking changes

<!-- Anything that changes existing behavior, removes a feature,
modifies the on-disk schema (`projects.json`, `removed.jsonl`), or
changes the CLI entry-point? Document explicitly here, with a
migration note for existing users. -->

## Related issues

<!-- Closes #123, refs #456, etc. -->

## Checklist

- [ ] I have read [CONTRIBUTING.md](../CONTRIBUTING.md)
- [ ] I agree to the project's [Code of Conduct](../CODE_OF_CONDUCT.md)
- [ ] My commit messages explain the why, not just the what
- [ ] I have added myself to the contributors section if this is my
      first contribution (optional)
